static __attribute__((always_inline)) inline int folded(int x) { return 3*x; }
__attribute__((noinline)) int outer(int x) { return folded(x) + 1; }
