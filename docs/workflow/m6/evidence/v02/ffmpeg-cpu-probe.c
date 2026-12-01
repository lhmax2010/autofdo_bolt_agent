extern int printf(const char *, ...);
extern unsigned long getauxval(unsigned long);
extern int av_get_cpu_flags(void);
int main(void) {
    return printf("av_get_cpu_flags=0x%x\nHWCAP=0x%lx\nHWCAP2=0x%lx\n",
                  (unsigned)av_get_cpu_flags(), getauxval(16), getauxval(26)) < 0;
}
