static int64_t ones_count(int64_t x) {
    return __builtin_popcountll((uint64_t)x);
}

static int64_t leading_zeros(int64_t x) {
    return x ? __builtin_clzll((uint64_t)x) : 64;
}

static int64_t trailing_zeros(int64_t x) {
    return x ? __builtin_ctzll((uint64_t)x) : 64;
}

// Keep both conversions in range, including the sign bit alone.
static int64_t signed_bits(uint64_t bits) {
    return bits <= INT64_MAX ? (int64_t)bits : -1-(int64_t)~bits;
}

static int64_t wrapping_add(int64_t x, int64_t y) {
    return signed_bits((uint64_t)x + (uint64_t)y);
}

static int64_t wrapping_sub(int64_t x, int64_t y) {
    return signed_bits((uint64_t)x - (uint64_t)y);
}

static int64_t wrapping_mul(int64_t x, int64_t y) {
    return signed_bits((uint64_t)x * (uint64_t)y);
}

static int64_t shift_left(int64_t x, int64_t k, uint64_t site) {
    if ((uint64_t)k >= 64) { shiftRange(site); return 0; }
    return signed_bits((uint64_t)x << k);
}

static int64_t shift_right(int64_t x, int64_t k, uint64_t site) {
    if ((uint64_t)k >= 64) { shiftRange(site); return 0; }
    return signed_bits((uint64_t)x >> k);
}

static int64_t rotate_left(int64_t x, int64_t k) {
    uint64_t bits = (uint64_t)x;
    unsigned shift = (unsigned)k & 63;
    bits = (bits << shift) | (bits >> ((64-shift) & 63));
    return signed_bits(bits);
}

static int64_t bit_and(int64_t x, int64_t y) {
    return x & y;
}

static int64_t bit_or(int64_t x, int64_t y) {
    return x | y;
}

static int64_t bit_xor(int64_t x, int64_t y) {
    return x ^ y;
}

static int64_t bit_not(int64_t x) {
    return ~x;
}

// Copy binary64 object representations without evaluating a signaling NaN.
static int64_t float_to_bits(double x) {
    int64_t bits;
    memcpy(&bits,&x,sizeof bits);
    return bits;
}

static double float_from_bits(int64_t bits) {
    double x;
    memcpy(&x,&bits,sizeof x);
    return x;
}
