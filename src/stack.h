#include <pthread.h>
// Darwin hides these declarations under _POSIX_C_SOURCE.
extern void *pthread_get_stackaddr_np(pthread_t);
extern size_t pthread_get_stacksize_np(pthread_t);

// Measure below the current frame, including its locals. Leave room to report.
static __attribute__((noinline)) int stackLow(void) {
    static _Thread_local uintptr_t limit;
    if (!limit) {
        pthread_t self = pthread_self();
        limit = (uintptr_t)pthread_get_stackaddr_np(self) - pthread_get_stacksize_np(self) + 256 * 1024;
    }
    return (uintptr_t)__builtin_frame_address(0) <= limit;
}
