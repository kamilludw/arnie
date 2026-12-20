#include <errno.h>

// The current thread owns the only wait. A deadline wins on equal readings.
static OptBool taskWait(int64_t cutoff, int64_t delay) {
    if (delay < 0) return (OptBool){0};
    if (cutoff == INT64_MIN) return (OptBool){1,0};
    OptInt reading = monotonic_ms();
    int64_t expiry;
    if (!reading.present || __builtin_add_overflow(reading.value,delay,&expiry))
        return (OptBool){0};
    for (;;) {
        if (reading.value >= cutoff) return (OptBool){1,0};
        if (reading.value >= expiry) return (OptBool){1,1};
        int64_t ms = (cutoff < expiry ? cutoff : expiry) - reading.value;
#ifdef ARNIE_DETERMINISTIC
        testMillis += ms;
#else
        struct timespec span = {ms/1000, (ms%1000)*1000000};
        if (nanosleep(&span,NULL) && errno != EINTR) return (OptBool){0};
#endif
        reading = monotonic_ms();
        if (!reading.present) return (OptBool){0};
    }
}
