#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static size_t allocations;

// The length cap bounds the sum by 4096 * 99 and every index by 8192.
static int64_t sales(const unsigned char *s, int64_t n) {
    if (n > 8192 || n % 2) return -1;
    int64_t total = 0;
    for (int64_t i = 0; i < n; i += 2) {
        int64_t a = s[i] - '0', b = s[i+1] - '0';
        if (a < 0 || a > 9 || b < 0 || b > 9) return -1;
        total += 10*a + b;
    }
    return total;
}

static int64_t outage(const unsigned char *s, int64_t n) {
    if (n > 8192) return -1;
    int64_t longest = 0, current = 0;
    for (int64_t i = 0; i < n; ++i) {
        if (s[i] == '0') {
            if (++current > longest) longest = current;
        } else if (s[i] == '1') current = 0;
        else return -1;
    }
    return longest;
}

typedef int64_t (*Work)(const unsigned char *, int64_t);

static int64_t operation(Work work, const char *a, const char *b) {
    size_t left = strlen(a), right = strlen(b);
    if (left >= INT64_MAX || right > INT64_MAX - left) exit(2);
    unsigned char *s = malloc(left + right + 1);
    if (!s) exit(2);
    ++allocations;
    memcpy(s, a, left);
    memcpy(s + left, b, right + 1);
    int64_t result = work(s, (int64_t)(left + right));
    free(s);
    return result;
}

static int64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(2);
    return (int64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    Work work = !strcmp(argv[1], "sales") ? sales : !strcmp(argv[1], "outage") ? outage : NULL;
    if (!work) return 2;
    int64_t (*volatile run)(Work, const char *, const char *) = operation;
    int64_t samples[9];
    volatile int64_t result = 0;
    for (int i = -2; i < 9; ++i) {
        if (!i) allocations = 0;
        int64_t start = now();
        for (int j = 0; j < 64; ++j) result = run(work, argv[2], argv[3]);
        if (i >= 0) samples[i] = now() - start;
    }
    printf("%" PRId64 " %zu", result, allocations);
    for (int i = 0; i < 9; ++i) printf(" %" PRId64, samples[i]);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}
