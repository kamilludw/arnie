#ifdef __APPLE__
#include <sys/random.h>
#endif

static OptInt random_entropy(void) {
#ifdef __APPLE__
    uint64_t bits;
    int status = getentropy(&bits,sizeof bits);
    if (status == 0) return (OptInt){1,(int64_t)(bits >> 1)};
#endif
    return (OptInt){0};
}
