/* Link one uninstrumented instance into the E process via a shared library. */
#define _GNU_SOURCE
#include <elf.h>
#include <errno.h>
#include <inttypes.h>
#include <link.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { CAPACITY = 1 << 17, MAX_BUILD_ID = 64 };
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static uintptr_t seen[CAPACITY];
static uintptr_t order[CAPACITY];
static size_t count, dropped;
static bool closed;

static uintptr_t code_address(uintptr_t address) {
#if defined(__arm__)
    return address & ~(uintptr_t)1;
#else
    return address;
#endif
}

__attribute__((noinline, no_instrument_function, visibility("default")))
void __cyg_profile_func_enter_bare(void) {
    uintptr_t address = code_address(
        (uintptr_t)__builtin_extract_return_addr(__builtin_return_address(0)));
    if (!address)
        return;

    size_t index = ((address >> 1) * UINT32_C(2654435761)) & (CAPACITY - 1);
    pthread_mutex_lock(&lock);
    if (!closed) {
        for (size_t i = 0; i < CAPACITY; ++i) {
            uintptr_t previous = seen[index];
            if (previous == address)
                break;
            if (!previous) {
                seen[index] = address;
                order[count++] = address;
                break;
            }
            if (i + 1 == CAPACITY)
                ++dropped;
            index = (index + 1) & (CAPACITY - 1);
        }
    }
    pthread_mutex_unlock(&lock);
}

struct location {
    uintptr_t call_site;
    uintptr_t return_pc;
    uintptr_t bias;
    const unsigned char *build_id;
    size_t id_len;
};

static bool build_id(const struct dl_phdr_info *info, struct location *loc) {
    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const ElfW(Phdr) *segment = &info->dlpi_phdr[i];
        if (segment->p_type != PT_NOTE || !segment->p_memsz)
            continue;
        const unsigned char *notes =
            (const unsigned char *)(info->dlpi_addr + segment->p_vaddr);
        size_t rem = segment->p_memsz;
        while (rem >= sizeof(ElfW(Nhdr))) {
            ElfW(Nhdr) note;
            memcpy(&note, notes, sizeof(note));
            notes += sizeof(note);
            rem -= sizeof(note);
            if (note.n_namesz > rem || note.n_descsz > rem)
                break;
            size_t nname = ((size_t)note.n_namesz + 3) & ~(size_t)3;
            size_t ndesc = ((size_t)note.n_descsz + 3) & ~(size_t)3;
            if (nname > rem || ndesc > rem - nname)
                break;
            if (note.n_type == NT_GNU_BUILD_ID && note.n_namesz == 4 &&
                memcmp(notes, "GNU", 4) == 0 && note.n_descsz &&
                note.n_descsz <= MAX_BUILD_ID) {
                loc->build_id = notes + nname;
                loc->id_len = note.n_descsz;
                return true;
            }
            notes += nname + ndesc;
            rem -= nname + ndesc;
        }
    }
    return false;
}

static int locate(struct dl_phdr_info *info, size_t size, void *opaque) {
    (void)size;
    struct location *loc = opaque;
    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const ElfW(Phdr) *segment = &info->dlpi_phdr[i];
        if (segment->p_type != PT_LOAD || !(segment->p_flags & PF_X))
            continue;
        uintptr_t start = info->dlpi_addr + segment->p_vaddr;
        if (loc->call_site < start || loc->call_site - start >= segment->p_memsz)
            continue;
        loc->bias = info->dlpi_addr;
        return build_id(info, loc);
    }
    return 0;
}

static void write_trace(void) {
    const char *path = getenv("AFDO_M6_ENTRY_LOG");
    if (!path || !*path)
        return;
    pthread_mutex_lock(&lock);
    closed = true;
    pthread_mutex_unlock(&lock);

    FILE *out = fopen(path, "wx");
    if (!out)
        return;
    fprintf(out, "M6-entry-v1\t%zu\t%zu\n", count, dropped);
    size_t unresolved = 0;
    for (size_t i = 0; i < count; ++i) {
        struct location loc = {.call_site = order[i] - 1, .return_pc = order[i]};
        if (!dl_iterate_phdr(locate, &loc)) {
            ++unresolved;
            continue;
        }
        fprintf(out, "%zu\t", i);
        for (size_t j = 0; j < loc.id_len; ++j)
            fprintf(out, "%02x", (unsigned)loc.build_id[j]);
        fprintf(out, "\t%" PRIxPTR "\n", loc.return_pc - loc.bias);
    }
    /* Readers require this footer and a complete sequence. */
    fprintf(out, "END\t%zu\n", unresolved);
    fclose(out);
}

__attribute__((constructor, no_instrument_function))
static void register_trace(void) {
    atexit(write_trace);
}
