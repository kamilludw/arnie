// IR: base
// Shared with generated C. Keep checked arithmetic identical in both stages.
#include <stdint.h>
#include <float.h>
#include <math.h>
_Static_assert(FLT_RADIX == 2 && DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 &&
               DBL_MIN_EXP == -1021 && sizeof(double) == 8, "binary64 required");
#pragma STDC FP_CONTRACT OFF

// IR: calc
static int checked(char op, int64_t a, int64_t b, int64_t *out) {
    switch (op) {
        case '+': return __builtin_add_overflow(a, b, out);
        case '-': return __builtin_sub_overflow(a, b, out);
        case '*': return __builtin_mul_overflow(a, b, out);
        default:
            if (!b) return 2;
            if (a == INT64_MIN && b == -1) return 1;
            *out = op == '/' ? a / b : a % b;
            return 0;
    }
}

// IR: unicode
#include <stddef.h>
static int64_t utf8_length(const unsigned char *p, size_t n) {
    int64_t count = 0;
    const unsigned char *end = p+n;
    while (p < end) {
        ++count;
        unsigned char first = *p++;
        if (first < 128) continue;
        if (p == end || first < 0xc2 || first > 0xf4 ||
            (first == 0xe0 && *p < 0xa0) || (first == 0xed && *p >= 0xa0) ||
            (first == 0xf0 && *p < 0x90) || (first == 0xf4 && *p >= 0x90))
            return -1;
        int rest = first < 0xe0 ? 1 : first < 0xf0 ? 2 : 3;
        while (rest--) if (p == end || (*p++ & 0xc0) != 0x80) return -1;
    }
    return count;
}
