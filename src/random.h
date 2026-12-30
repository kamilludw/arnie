#ifdef __APPLE__
#include <pthread.h>
#include <sys/random.h>

// Only the child writes this counter, before it can start more threads.
// Avoid touching thread-local storage or taking locks in the fork hook.
static uint64_t entropyGeneration;
static int entropyReady;
static void entropyChild(void) {
    entropyGeneration++;
}
static void entropySetup(void) {
    entropyReady = pthread_atfork(NULL,NULL,entropyChild) == 0;
}
#endif

static OptInt random_entropy(void) {
#ifdef __APPLE__
    enum { batch = 32 };
    static pthread_once_t once = PTHREAD_ONCE_INIT;
    static _Thread_local uint64_t words[batch], generation;
    static _Thread_local unsigned left;
    volatile uint64_t *slots = words;
    if (!left || generation != entropyGeneration) {
        left = 0;
        if (pthread_once(&once,entropySetup) || !entropyReady) return (OptInt){0};
        int status = getentropy(words,sizeof words);
        if (status != 0) {
            for (unsigned i=0; i<batch; i++) slots[i] = 0;
            return (OptInt){0};
        }
        generation = entropyGeneration;
        left = batch;
    }
    unsigned i = batch-left;
    left--;
    uint64_t bits = slots[i];
    slots[i] = 0;
    return (OptInt){1,(int64_t)(bits >> 1)};
#else
    return (OptInt){0};
#endif
}
