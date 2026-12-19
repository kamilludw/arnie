// SplitMix64 at a signed index. All state arithmetic wraps modulo 2^64.
static int64_t random_at(int64_t seed, int64_t index) {
    uint64_t x = (uint64_t)seed + ((uint64_t)index + 1) * UINT64_C(0x9e3779b97f4a7c15);
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return (int64_t)((x ^ (x >> 31)) >> 1);
}

#if defined(__APPLE__) || defined(__linux__)
#include <sys/random.h>
#endif

static OptInt random_entropy(void) {
#if defined(__APPLE__) || defined(__linux__)
    uint64_t bits;
#ifdef __APPLE__
    int status = getentropy(&bits,sizeof bits);
    if (status != 0) return (OptInt){0};
#else
    long count = getrandom(&bits,sizeof bits,0);
    if (count != (long)sizeof bits) return (OptInt){0};
#endif
    return (OptInt){1,(int64_t)(bits >> 1)};
#else
    return (OptInt){0};
#endif
}
