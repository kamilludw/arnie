static int64_t ones_count(int64_t x) {
    return __builtin_popcountll((uint64_t)x);
}

static int64_t leading_zeros(int64_t x) {
    return x ? __builtin_clzll((uint64_t)x) : 64;
}

static int64_t trailing_zeros(int64_t x) {
    return x ? __builtin_ctzll((uint64_t)x) : 64;
}

static int64_t rotate_left(int64_t x, int64_t k) {
    uint64_t bits = (uint64_t)x;
    unsigned shift = (unsigned)k & 63;
    bits = (bits << shift) | (bits >> ((64-shift) & 63));
    // Keep both conversions in range, including the sign bit alone.
    return bits <= INT64_MAX ? (int64_t)bits : -1-(int64_t)~bits;
}
