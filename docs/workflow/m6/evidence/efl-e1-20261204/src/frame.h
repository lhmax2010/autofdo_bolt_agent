#ifndef M6_E1_FRAME_H
#define M6_E1_FRAME_H
#include <stdint.h>
#include <stdatomic.h>
#include <time.h>

struct frame_receipt {
    uint32_t magic, pid;
    uint64_t resolution_ns, start_ns, end_ns;
    atomic_uint complete;
    uint32_t reserved;
};
_Static_assert(sizeof(struct frame_receipt) == 40, "frame receipt ABI");
#define FRAME_MAGIC 0x45314631u
static inline uint64_t ns(struct timespec value) {
    return (uint64_t)value.tv_sec * 1000000000u + value.tv_nsec;
}
#endif
