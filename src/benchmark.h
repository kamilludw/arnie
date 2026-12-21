// IR: benchmark
// Embedded only in benchmark translations. Keep batch sizes shared with the driver.
#include <time.h>

static int64_t now_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return (int64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

static int measure(int64_t (*volatile operation)(void)) {
    int64_t samples[SAMPLES];
    volatile int64_t checksum = 0;
    for (int i=-WARMUPS; i<SAMPLES; i++) {
        if (!i) benchAllocations = 0;
        int64_t start = now_ns();
        for (int j=0; j<BATCH; j++) checksum = operation();
        int64_t elapsed = now_ns()-start;
        if (i>=0) samples[i] = elapsed;
    }
    printf("%lld %zu",(long long)checksum,benchAllocations);
    for (int i=0; i<SAMPLES; i++) printf(" %lld",(long long)samples[i]);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}
