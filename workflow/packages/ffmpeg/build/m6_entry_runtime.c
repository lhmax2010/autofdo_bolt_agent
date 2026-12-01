/* Share a single uninstrumented recorder across the instrumented process. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <elf.h>
#include <errno.h>
#include <inttypes.h>
#include <link.h>
#include <limits.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <unistd.h>

enum { CAPACITY = 1 << 17, MAX_BUILD_ID = 64 };
/* The high bit seals admission. Lower bits count admitted callbacks. */
#define CLOSED (UINT_MAX / 2 + 1u)
_Static_assert(ATOMIC_POINTER_LOCK_FREE == 2 && ATOMIC_INT_LOCK_FREE == 2,
               "entry recording requires native lock-free atomics");
static atomic_uint admission, count, dropped, late;
static _Atomic(uintptr_t) seen[CAPACITY];
static uintptr_t order[CAPACITY];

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
    unsigned state = atomic_load_explicit(&admission, memory_order_relaxed);
    do {
        if (state & CLOSED) {
            atomic_fetch_add_explicit(&late, 1, memory_order_relaxed);
            return;
        }
    } while (!atomic_compare_exchange_weak_explicit(
        &admission, &state, state + 1, memory_order_acquire, memory_order_relaxed));

    for (size_t probe = 0; probe < CAPACITY; ++probe) {
        uintptr_t previous = atomic_load_explicit(&seen[index], memory_order_relaxed);
        if (!previous && atomic_compare_exchange_strong_explicit(
                &seen[index], &previous, address, memory_order_relaxed, memory_order_relaxed)) {
            unsigned slot = atomic_fetch_add_explicit(&count, 1, memory_order_relaxed);
            order[slot] = address;
            break;
        }
        if (previous == address)
            break;
        if (probe + 1 == CAPACITY)
            atomic_fetch_add_explicit(&dropped, 1, memory_order_relaxed);
        index = (index + 1) & (CAPACITY - 1);
    }
    atomic_fetch_sub_explicit(&admission, 1, memory_order_acq_rel);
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

static void write_cpu_snapshot(void);

static void write_trace(void) {
    const char *path = getenv("AFDO_M6_ENTRY_LOG");
    if (!path || !*path) {
        write_cpu_snapshot();
        return;
    }
    if (atomic_fetch_or_explicit(&admission, CLOSED, memory_order_acq_rel) & CLOSED)
        return;
    while (atomic_load_explicit(&admission, memory_order_acquire) != CLOSED)
        sched_yield();
    write_cpu_snapshot();

    FILE *out = fopen(path, "wx");
    if (!out)
        return;
    unsigned size = atomic_load_explicit(&count, memory_order_relaxed);
    fprintf(out, "M6-entry-v2\t%u\t%u\n", size,
            atomic_load_explicit(&dropped, memory_order_relaxed));
    size_t unresolved = 0;
    for (size_t i = 0; i < size; ++i) {
        struct location loc = {.call_site = order[i] - 1, .return_pc = order[i]};
        if (!dl_iterate_phdr(locate, &loc)) {
            ++unresolved;
            continue;
        }
        fprintf(out, "%zu\t", i);
        for (size_t j = 0; j < loc.id_len; ++j)
            fprintf(out, "%02x", (unsigned)loc.build_id[j]);
        fprintf(out, "\t%" PRIxPTR "\t%" PRIxPTR "\n", loc.return_pc - loc.bias, loc.bias);
    }
    /* Readers require this footer and a complete sequence. */
    fprintf(out, "END\t%zu\t%u\n", unresolved,
            atomic_load_explicit(&late, memory_order_relaxed));
    fclose(out);
}

static void write_cpu_snapshot(void) {
    const char *path = getenv("AFDO_M6_CPU_LOG");
    if (!path || !*path)
        return;
    int (*av_cpu_flags)(void) = (int (*)(void))dlsym(RTLD_DEFAULT, "av_get_cpu_flags");
    if (!av_cpu_flags)
        return;
    FILE *out = fopen(path, "wx");
    if (!out)
        return;
    fprintf(out, "av_get_cpu_flags=0x%x\nHWCAP=0x%lx\nHWCAP2=0x%lx\n",
            (unsigned)av_cpu_flags(), getauxval(AT_HWCAP), getauxval(AT_HWCAP2));
    fclose(out);
}

__attribute__((constructor, no_instrument_function))
static void register_trace(void) {
    atexit(write_trace);
}
