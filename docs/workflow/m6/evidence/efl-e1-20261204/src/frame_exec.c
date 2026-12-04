#define _POSIX_C_SOURCE 200809L
#include "frame.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 5) {
        fprintf(stderr, "Usage: frame-exec RECEIPT SHIM WINDOW_NAME PROGRAM [args...]\n");
        return 2;
    }
    if (argv[2][0] != '/') return 2;
    int fd = open(argv[1], O_EXCL | O_CREAT | O_RDWR, 0600);
    if (fd < 0 || ftruncate(fd, sizeof(struct frame_receipt))) return 3;
    struct frame_receipt *r = mmap(NULL, sizeof(*r), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (r == MAP_FAILED) return 4;
    char number[32];
    snprintf(number, sizeof(number), "%d", fd);
    if (setenv("M6_E1_FRAME_FD", number, 1) || setenv("LD_PRELOAD", argv[2], 1) ||
        setenv("M6_E1_WINDOW_NAME", argv[3], 1)) return 5;
    struct timespec t;
    if (clock_getres(CLOCK_MONOTONIC, &t)) return 6;
    r->resolution_ns = ns(t);
    r->magic = FRAME_MAGIC;
    r->pid = getpid();
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return 6;
    r->start_ns = ns(t);
    execv(argv[4], argv+4);
    perror("execv");
    return 127;
}
