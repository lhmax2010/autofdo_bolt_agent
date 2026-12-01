__attribute__((noinline))
unsigned sample(unsigned i) { return i % 7 ? i-1 : i+3; }
int main(void) {
    volatile unsigned sum = 0;
    for (unsigned i = 0; i < 64; i++) sum += sample(i);
    return sum != 1992;
}
