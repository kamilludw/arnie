// Shared with generated C. Keep checked arithmetic identical in both stages.
#include <stdint.h>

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
