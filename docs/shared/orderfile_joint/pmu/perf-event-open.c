/* Read-only RPi4 ARM EABI probe. The opened events are disabled and closed immediately. */
typedef unsigned int u32;
typedef unsigned long long u64;

/* Linux perf_event_attr VER0, from include/uapi/linux/perf_event.h. */
static struct {
    u32 type;
    u32 size;
    u64 config;
    u64 sample_period;
    u64 sample_type;
    u64 read_format;
    u64 flags;
    u32 wakeup_events;
    u32 bp_type;
    u64 config1;
} attr = { .size = 64 };
_Static_assert(sizeof(attr) == 64, "perf_event_attr VER0");

static long arm_syscall(long number, long arg0, long arg1, long arg2, long arg3, long arg4) {
    register long r0 __asm__("r0") = arg0;
    register long r1 __asm__("r1") = arg1;
    register long r2 __asm__("r2") = arg2;
    register long r3 __asm__("r3") = arg3;
    register long r4 __asm__("r4") = arg4;
    register long r7 __asm__("r7") = number;
    __asm__ volatile("svc #0" : "+r"(r0) : "r"(r1), "r"(r2), "r"(r3), "r"(r4), "r"(r7) : "memory", "cc");
    return r0;
}

static void output(const char *string) {
    unsigned int length = 0;
    while (string[length])
        ++length;
    arm_syscall(4, 1, (long)string, length, 0, 0);
}

static void probe(const char *name, u32 type, u64 config, u64 flags) {
    attr.type = type;
    attr.config = config;
    attr.flags = flags;
    /* perf_event_open(attr, self, any CPU, no group, close-on-exec). */
    long result = arm_syscall(364, (long)&attr, 0, -1, -1, 8);
    char digits[12] = {0};
    char *end = digits + sizeof(digits) - 1;
    unsigned int error = result < 0 ? (unsigned int)-result : 0;
    do {
        *--end = '0' + error % 10;
        error /= 10;
    } while (error != 0);
    output(name);
    output(" errno=");
    output(end);
    output("\n");
    if (result >= 0)
        arm_syscall(6, result, 0, 0, 0, 0);
}

void _start(void) {
    probe("cycles default", 0, 0, 1);
    probe("task-clock default", 1, 1, 1);
    probe("cycles user", 0, 0, 1 | (1 << 5) | (1 << 6));
    probe("task-clock user", 1, 1, 1 | (1 << 5) | (1 << 6));
    arm_syscall(1, 0, 0, 0, 0, 0);
    __builtin_unreachable();
}
