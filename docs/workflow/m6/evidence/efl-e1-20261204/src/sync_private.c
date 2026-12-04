#define _POSIX_C_SOURCE 200809L
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
int main(int argc, char **argv) {
    for (int i = 1; i < argc; ++i) {
        int fd = open(argv[i], O_RDWR | O_NOFOLLOW);
        struct stat st;
        if (fd < 0 || fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=getuid() || fsync(fd)) {
            perror(argv[i]); return 1;
        }
        if (close(fd)) return 1;
    }
    return 0;
}
