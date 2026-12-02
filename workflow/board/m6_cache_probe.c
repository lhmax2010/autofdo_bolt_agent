/* Inspect or evict one private input file, and time an exec/wait4 pair. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static void fail(const char *action)
{
    perror(action);
    exit(1);
}

static int64_t elapsed_ns(struct timespec left, struct timespec right)
{
    return ((int64_t)right.tv_sec - left.tv_sec) * INT64_C(1000000000) +
           right.tv_nsec - left.tv_nsec;
}

static int run(char **command)
{
    struct timespec begin, end;
    struct rusage usage;
    int status;
    if (clock_gettime(CLOCK_MONOTONIC, &begin))
        fail("clock_gettime");
    pid_t pid = fork();
    if (pid == -1)
        fail("fork");
    if (pid == 0) {
        execvp(command[0], command);
        perror("execvp");
        _exit(127);
    }
    while (wait4(pid, &status, 0, &usage) == -1)
        if (errno != EINTR)
            fail("wait4");
    if (clock_gettime(CLOCK_MONOTONIC, &end))
        fail("clock_gettime");
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    fprintf(stderr, "M6_TIMING pid=%d elapsed_ns=%" PRId64 " major_faults=%ld status=%d\n",
            (int)pid, elapsed_ns(begin, end), usage.ru_majflt, code);
    return code;
}

static size_t select_page(const char *value, size_t pages)
{
    char *end;
    errno = 0;
    unsigned long long page = strtoull(value, &end, 10);
    if (errno || end == value || *end || page >= pages) {
        fprintf(stderr, "invalid file page: %s\n", value);
        exit(2);
    }
    return (size_t)page;
}

static void inspect(char **argv, int argc)
{
    const char *mode = argv[1];
    int cold = strcmp(mode, "cold") == 0;
    int hot = strcmp(mode, "hot") == 0;
    int touch = strcmp(mode, "touch") == 0;
    if (!cold && !hot && !touch && strcmp(mode, "state") != 0) {
        fputs("unknown cache probe mode\n", stderr);
        exit(2);
    }
    if ((touch && argc < 4) || (!touch && argc != 3)) {
        fputs("wrong number of cache probe arguments\n", stderr);
        exit(2);
    }
    int fd = open(argv[2], O_RDONLY | O_CLOEXEC);
    if (fd == -1)
        fail("open input");
    struct stat st;
    if (fstat(fd, &st))
        fail("fstat");
    if (!S_ISREG(st.st_mode) || st.st_size <= 0 || (uintmax_t)st.st_size > SIZE_MAX) {
        fputs("expected nonempty addressable regular file\n", stderr);
        exit(2);
    }
    size_t length = (size_t)st.st_size;
    long number = sysconf(_SC_PAGESIZE);
    if (number <= 0)
        fail("sysconf");
    size_t page_size = (size_t)number;
    size_t pages = 1 + (length - 1) / page_size;
    if (cold) {
        errno = posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
        if (errno)
            fail("POSIX_FADV_DONTNEED");
    }
    volatile unsigned char *map = mmap(NULL, length, PROT_READ, MAP_SHARED, fd, 0);
    if (map == MAP_FAILED)
        fail("mmap");
    if (hot)
        for (size_t page = 0; page < pages; page++)
            (void)map[page * page_size];
    if (touch)
        for (int i = 3; i < argc; i++)
            (void)map[select_page(argv[i], pages) * page_size];
    unsigned char *flags = calloc(pages, 1);
    if (!flags)
        fail("calloc");
    if (mincore((void *)map, length, flags))
        fail("mincore");
    size_t count = 0;
    for (size_t i = 0; i < pages; i++)
        count += flags[i] & 1;
    printf("page_size=%zu pages=%zu resident=%zu file_dev=%ju inode=%ju address=0x%" PRIxPTR "\n",
           page_size, pages, count, (uintmax_t)st.st_dev, (uintmax_t)st.st_ino, (uintptr_t)map);
    fputs("resident_pages=", stdout);
    int comma = 0;
    for (size_t i = 0; i < pages; i++) {
        if (flags[i] & 1) {
            printf("%s%zu", comma ? "," : "", i);
            comma = 1;
        }
    }
    putchar('\n');
    free(flags);
    if (munmap((void *)map, length) || close(fd))
        fail("unmap/close");
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fputs("usage: m6-cache state|cold|hot|touch FILE [PAGE ...], or m6-cache run COMMAND ...\n", stderr);
        return 2;
    }
    if (!strcmp(argv[1], "run"))
        return run(argv + 2);
    inspect(argv, argc);
    return 0;
}
