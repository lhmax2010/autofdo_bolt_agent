#include <pthread.h>
#include <signal.h>
#include <unistd.h>
#include <sys/wait.h>
__attribute__((noinline)) static int observed(int v) { return v + getpid(); }
__attribute__((noinline)) static void *worker(void *unused) {
    (void)unused;
    for (int i = 0; i < 4000; ++i) (void)observed(i);
    return 0;
}
int main(int argc, char **argv) {
    (void)argv;
    pthread_t thread;
    if (pthread_create(&thread, 0, worker, 0)) return 2;
    worker(0);
    if (pthread_join(thread, 0)) return 3;
    pid_t child = fork();
    if (!child) { worker(0); _exit(0); }
    int status;
    if (child < 0 || waitpid(child, &status, 0) != child || status != 0) return 4;
    if (argc > 1) raise(SIGKILL);
    return 0;
}
