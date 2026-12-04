/* ARM bare hook and GNU build-id attribution follow the M6 first-entry recorder. */
#define _GNU_SOURCE
#include <elf.h>
#include <fcntl.h>
#include <link.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

enum { CAPACITY = 1 << 17, MAX_BUILD_ID = 64 };
_Static_assert(ATOMIC_INT_LOCK_FREE == 2 && ATOMIC_POINTER_LOCK_FREE == 2,
               "native atomic instructions required");
#include "provider.inc"

struct entry {
    atomic_uint committed;
    uint32_t id_len;
    uint64_t relative_lr, load_bias;
    unsigned char build_id[MAX_BUILD_ID];
};
struct trace {
    char magic[8];
    uint32_t capacity, record_bytes;
    atomic_uint count, dropped;
    struct entry entries[CAPACITY];
};
_Static_assert(sizeof(struct entry) == 88 && __builtin_offsetof(struct trace, entries) == 24,
               "E1 trace format");
static struct trace *trace;
static _Atomic(uintptr_t) seen[CAPACITY];
static const char *directory;
/* 0 ready, 1 child needs its own journal, 2 child initialization in progress. */
static atomic_uint fork_state;

static void start_trace(void) {
    char path[4096];
    int length = snprintf(path, sizeof(path), "%s/%ld.e1", directory, (long)getpid());
    if (length < 0 || (size_t)length >= sizeof(path)) return;
    int fd = open(path, O_CREAT | O_EXCL | O_RDWR | O_CLOEXEC, 0600);
    if (fd < 0) return;
    if (ftruncate(fd, sizeof(struct trace)) == 0) {
        struct trace *map = mmap(NULL, sizeof(*map), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (map != MAP_FAILED) {
            memcpy(map->magic, "M6E1LR1", 8);
            map->capacity = CAPACITY;
            map->record_bytes = sizeof(struct entry);
            trace = map;
        }
    }
    close(fd);
}

static void after_fork(void) {
    /* Parent's shared mapping must never receive the child's events. */
    trace = NULL;
    atomic_store_explicit(&fork_state, 1, memory_order_release);
}

__attribute__((constructor))
static void initialize(void) {
    directory = getenv("M6_E1_TRACE_DIR");
    if (!directory || !*directory) return;
    if (pthread_atfork(NULL, NULL, after_fork) == 0) start_trace();
}

__attribute__((noinline, no_instrument_function, visibility("default")))
void __cyg_profile_func_enter_bare(void) {
    if (atomic_load_explicit(&fork_state, memory_order_acquire)) {
        unsigned expected = 1;
        if (atomic_compare_exchange_strong(&fork_state, &expected, 2)) {
            memset(seen, 0, sizeof(seen));
            start_trace();
            atomic_store_explicit(&fork_state, 0, memory_order_release);
        } else {
            while (atomic_load_explicit(&fork_state, memory_order_acquire)) {}
        }
    }
    struct trace *out = trace;
    if (!out) return;
    uintptr_t lr = (uintptr_t)__builtin_extract_return_addr(__builtin_return_address(0));
#if defined(__arm__)
    lr &= ~(uintptr_t)1;
#endif
    if (!lr) return;
    size_t index = ((lr >> 1) * UINT32_C(2654435761)) & (CAPACITY - 1);
    for (unsigned n = 0; n < CAPACITY; ++n, index = (index + 1) & (CAPACITY - 1)) {
        uintptr_t previous = atomic_load_explicit(&seen[index], memory_order_relaxed);
        if (previous == lr) return;
        if (previous || !atomic_compare_exchange_strong_explicit(
                &seen[index], &previous, lr, memory_order_relaxed, memory_order_relaxed)) {
            if (previous == lr) return;
            continue;
        }
        unsigned slot = atomic_fetch_add_explicit(&out->count, 1, memory_order_relaxed);
        struct entry *row = &out->entries[slot];
        struct location loc = {.call_site = lr - 1, .return_pc = lr};
        if (dl_iterate_phdr(locate, &loc)) {
            row->id_len = loc.id_len;
            memcpy(row->build_id, loc.build_id, loc.id_len);
        }
        row->relative_lr = lr - loc.bias;
        row->load_bias = loc.bias;
        atomic_store_explicit(&row->committed, 1, memory_order_release);
        return;
    }
    atomic_fetch_add_explicit(&out->dropped, 1, memory_order_relaxed);
}
