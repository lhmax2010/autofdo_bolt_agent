#define _GNU_SOURCE
#include "frame.h"
#include <Elementary.h>
#include <dlfcn.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static struct frame_receipt *receipt;
static const char *expected_name;

__attribute__((constructor))
static void initialize(void) {
    const char *value = getenv("M6_E1_FRAME_FD");
    expected_name = getenv("M6_E1_WINDOW_NAME");
    if (!value || !expected_name) return;
    char *end;
    long fd = strtol(value, &end, 10);
    struct stat st;
    if (*end || fd < 0 || fstat(fd, &st) || st.st_size != sizeof(*receipt)) return;
    struct frame_receipt *r = mmap(NULL, sizeof(*r), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (r != MAP_FAILED && r->magic == FRAME_MAGIC && r->pid == (uint32_t)getpid())
        receipt = r;
}

static void quit_loop(void *unused) {
    (void)unused;
    const char *path = getenv("M6_E1_MAPS");
    if (path) {
        FILE *source = fopen("/proc/self/maps", "r");
        FILE *dest = fopen(path, "wx");
        if (!source || !dest) { efl_exit(1); return; }
        char buffer[4096];
        size_t n;
        int failed = 0;
        while ((n = fread(buffer, 1, sizeof(buffer), source)) != 0)
            if (fwrite(buffer, 1, n, dest) != n) { failed = 1; break; }
        failed |= ferror(source);
        fclose(source);
        if (fclose(dest) || failed) { efl_exit(1); return; }
    }
    efl_exit(0);
}

static void rendered(void *window, Evas *canvas, void *info) {
    const Evas_Event_Render_Post *event = info;
    if (!receipt || receipt->pid != (uint32_t)getpid() ||
        atomic_load_explicit(&receipt->complete, memory_order_relaxed) ||
        !event || !event->updated_area || !evas_object_visible_get(window)) return;
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC, &time)) return;
    receipt->end_ns = ns(time);
    atomic_store_explicit(&receipt->complete, 1, memory_order_release);
    evas_event_callback_del_full(canvas, EVAS_CALLBACK_RENDER_POST, rendered, window);
    ecore_job_add(quit_loop, NULL);
}

static void deleting(void *data, Evas *canvas, Evas_Object *win, void *info) {
    (void)data; (void)info;
    evas_event_callback_del_full(canvas, EVAS_CALLBACK_RENDER_POST, rendered, win);
}
static Evas_Object *watch(Evas_Object *win, const char *name) {
    if (receipt && win && name && !strcmp(expected_name, name) &&
        !evas_object_data_get(win, "m6-e1-first-frame")) {
        evas_object_data_set(win, "m6-e1-first-frame", receipt);
        evas_object_event_callback_add(win, EVAS_CALLBACK_DEL, deleting, NULL);
        evas_event_callback_add(evas_object_evas_get(win), EVAS_CALLBACK_RENDER_POST, rendered, win);
    }
    return win;
}

EAPI Evas_Object *elm_win_util_standard_add(const char *name, const char *title) {
    static Evas_Object *(*original)(const char *, const char *);
    if (!original) original = dlsym(RTLD_NEXT, "elm_win_util_standard_add");
    return original ? watch(original(name, title), name) : NULL;
}
EAPI Evas_Object *elm_win_add(Evas_Object *parent, const char *name, Elm_Win_Type type) {
    static Evas_Object *(*original)(Evas_Object *, const char *, Elm_Win_Type);
    if (!original) original = dlsym(RTLD_NEXT, "elm_win_add");
    return original ? watch(original(parent, name, type), name) : NULL;
}
