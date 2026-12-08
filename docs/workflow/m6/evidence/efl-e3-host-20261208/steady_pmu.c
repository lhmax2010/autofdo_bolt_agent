#define _GNU_SOURCE
#include <Ecore_Evas.h>
#include <Evas.h>
#include <errno.h>
#include <inttypes.h>
#include <linux/perf_event.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { Width = 640, Height = 360, Shapes = 64, Warm = 120, Frames = 960 };

static uint64_t monotonic_ns(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 0;
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

static int send_token(int fd, char token)
{
    ssize_t n;
    do { n = send(fd, &token, 1, MSG_NOSIGNAL); } while (n < 0 && errno == EINTR);
    return n == 1;
}

static int expect_token(int fd, char expected)
{
    char actual;
    ssize_t n;
    do { n = read(fd, &actual, 1); } while (n < 0 && errno == EINTR);
    return n == 1 && actual == expected;
}

static int render(int fd)
{
    if (!expect_token(fd, 'I') || ecore_evas_init() < 1) return 2;
    Ecore_Evas *ee = ecore_evas_buffer_new(Width, Height);
    if (!ee) return 3;
    ecore_evas_manual_render_set(ee, EINA_TRUE);
    Evas *canvas = ecore_evas_get(ee);
    Evas_Object *background = evas_object_rectangle_add(canvas), *scene[Shapes];
    if (!background) return 4;
    evas_object_resize(background, Width, Height);
    evas_object_color_set(background, 22, 29, 37, 255);
    evas_object_show(background);
    for (int i = 0; i < Shapes; ++i) {
        scene[i] = evas_object_rectangle_add(canvas);
        if (!scene[i]) return 4;
        evas_object_resize(scene[i], 38+i%17, 27+i%19);
        evas_object_color_set(scene[i], (i*13)%180, (i*17)%180, (i*23)%180, 192);
        evas_object_show(scene[i]);
    }
    uint64_t start = 0;
    for (int f = 0; f < Warm+Frames; ++f) {
        if (f == Warm) {
            evas_sync(canvas);
            if (!send_token(fd, 'W') || !expect_token(fd, 'G')) return 5;
            start = monotonic_ns();
        }
        for (int i = 0; i < Shapes; ++i)
            evas_object_move(scene[i], (i*71+f*3)%Width, (i*37+f*2)%Height);
        ecore_evas_manual_render(ee);
    }
    evas_sync(canvas);
    uint64_t end = monotonic_ns();
    if (!send_token(fd, 'E') || !expect_token(fd, 'D')) return 6;
    const uint32_t *pixels = ecore_evas_buffer_pixels_get(ee);
    if (!pixels || !start || end <= start) return 7;
    uint32_t digest = 2166136261u;
    for (size_t i = 0; i < Width*Height; ++i) digest = (digest^pixels[i])*16777619u;
    printf("RENDER warm=%d frames=%d elapsed_ns=%" PRIu64 " pixel_fnv=%08" PRIx32 "\n",
           Warm, Frames, end-start, digest);
    if (fflush(stdout)) return 8;
    ecore_evas_free(ee);
    ecore_evas_shutdown();
    return 0;
}

static int event(pid_t pid, uint64_t config, int leader)
{
    struct perf_event_attr attr = {0};
    attr.size = sizeof(attr);
    attr.type = PERF_TYPE_HARDWARE;
    attr.config = config;
    attr.inherit = 1;
    attr.disabled = leader < 0;
    attr.pinned = leader < 0;
    attr.exclude_kernel = 1;
    attr.exclude_hv = 1;
    attr.read_format = PERF_FORMAT_TOTAL_TIME_ENABLED | PERF_FORMAT_TOTAL_TIME_RUNNING;
    return syscall(__NR_perf_event_open, &attr, pid, -1, leader, PERF_FLAG_FD_CLOEXEC);
}

struct reading { uint64_t count, enabled, running; };
static int counter(int fd, struct reading *r)
{
    ssize_t n;
    do { n = read(fd, r, sizeof(*r)); } while (n < 0 && errno == EINTR);
    return n == sizeof(*r) && r->count && r->enabled && r->running == r->enabled;
}

int main(int argc, char **argv)
{
    const int oracle_only = argc == 2 && !strcmp(argv[1], "--pixels-only");
    if (argc != 1 && !oracle_only) return 64;
    if (!oracle_only && (getuid() != 5001 || geteuid() != 5001)) {
        fprintf(stderr, "PMU requires UID and EUID 5001\n"); return 65;
    }
    int p[2];
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, p)) return 66;
    pid_t pid = fork();
    if (pid < 0) return 67;
    if (pid == 0) {
        close(p[0]);
        _exit(render(p[1]));
    }
    close(p[1]);
    int cycles = -1, instructions = -1, ok = 1;
    if (!oracle_only) {
        cycles = event(pid, PERF_COUNT_HW_CPU_CYCLES, -1);
        if (cycles < 0) { perror("cycles perf_event_open"); ok = 0; }
        if (ok) {
            instructions = event(pid, PERF_COUNT_HW_INSTRUCTIONS, cycles);
            if (instructions < 0) { perror("instructions perf_event_open"); ok = 0; }
        }
    }
    if (ok) ok = send_token(p[0],'I') && expect_token(p[0],'W');
    if (ok && !oracle_only && ioctl(cycles, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP)) {
        perror("enable"); ok = 0;
    }
    if (ok) ok = send_token(p[0],'G') && expect_token(p[0],'E');
    if (ok && !oracle_only && ioctl(cycles, PERF_EVENT_IOC_DISABLE, PERF_IOC_FLAG_GROUP)) {
        perror("disable"); ok = 0;
    }
    if (ok) ok = send_token(p[0],'D');
    close(p[0]);
    int status;
    pid_t waited;
    do { waited = waitpid(pid,&status,0); } while (waited < 0 && errno == EINTR);
    if (!ok || waited != pid || !WIFEXITED(status) || WEXITSTATUS(status)) return 68;
    if (oracle_only) { puts("PIXELS_ONLY"); return 0; }
    struct reading c, i;
    if (!counter(cycles,&c) || !counter(instructions,&i)) {
        fputs("Invalid or multiplexed PMU counts\n",stderr); return 69;
    }
    printf("PMU cycles=%" PRIu64 " instructions=%" PRIu64
           " cycles_enabled_ns=%" PRIu64 " cycles_running_ns=%" PRIu64
           " instructions_enabled_ns=%" PRIu64 " instructions_running_ns=%" PRIu64 "\n",
           c.count,i.count,c.enabled,c.running,i.enabled,i.running);
    close(instructions);
    close(cycles);
    return 0;
}
