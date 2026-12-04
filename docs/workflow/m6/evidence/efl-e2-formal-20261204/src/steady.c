#include <Ecore_Evas.h>
#include <Evas.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>

enum { Width = 640, Height = 360, Shapes = 64, Warm = 12, Frames = 120 };
static int64_t stamp(void) {
    struct timespec t;
    return clock_gettime(CLOCK_MONOTONIC, &t) ? -1 : (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}
int main(void) {
    if (ecore_evas_init() < 1) return 2;
    Ecore_Evas *ee = ecore_evas_buffer_new(Width, Height);
    if (!ee) return 3;
    ecore_evas_manual_render_set(ee, EINA_TRUE);
    Evas *canvas = ecore_evas_get(ee);
    Evas_Object *background = evas_object_rectangle_add(canvas);
    evas_object_resize(background, Width, Height);
    evas_object_color_set(background, 22, 29, 37, 255);
    evas_object_show(background);
    Evas_Object *scene[Shapes];
    for (int i = 0; i < Shapes; i++) {
        scene[i] = evas_object_rectangle_add(canvas);
        if (!scene[i]) return 4;
        evas_object_resize(scene[i], 38+i%17, 27+i%19);
        evas_object_color_set(scene[i], (i*13)%180, (i*17)%180, (i*23)%180, 192);
        evas_object_show(scene[i]);
    }
    int64_t start = -1;
    for (int f = 0; f < Warm+Frames; f++) {
        if (f == Warm) start = stamp();
        for (int i = 0; i < Shapes; i++)
            evas_object_move(scene[i], (i*71+f*3)%Width, (i*37+f*2)%Height);
        ecore_evas_manual_render(ee);
    }
    const uint32_t *pixels = ecore_evas_buffer_pixels_get(ee);
    int64_t end = stamp();
    if (!pixels || start<0 || end<=start) return 5;
    uint32_t digest=2166136261u;
    for (size_t i=0; i<Width*Height; i++) digest=(digest^pixels[i])*16777619u;
    printf("STEADY frames=%d elapsed_ns=%" PRId64 " pixel_fnv=%08" PRIx32 "\n",
           Frames,end-start,digest);
    ecore_evas_free(ee);
    ecore_evas_shutdown();
    return 0;
}
