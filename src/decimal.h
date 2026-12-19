// All powers through 10^18 fit a signed integer. Validate before subtracting.
static OptInt decimal_scale(int64_t n, int64_t from, int64_t to, int nearest) {
    if (from < 0 || from > 18 || to < 0 || to > 18) return (OptInt){0};
    int64_t factor = 1;
    for (int64_t i=0; i<(from > to ? from-to : to-from); ++i) factor *= 10;
    if (from > to) {
        int64_t remainder = n % factor;
        if (remainder && !nearest) return (OptInt){0};
        n /= factor;
        // Compare the signed remainder directly, even for INT64_MIN inputs.
        if (remainder >= factor/2) ++n;
        if (remainder <= -factor/2) --n;
    } else if (__builtin_mul_overflow(n,factor,&n)) return (OptInt){0};
    return (OptInt){1,n};
}

static OptInt rescale_exact(int64_t n, int64_t from, int64_t to) {
    return decimal_scale(n,from,to,0);
}

static OptInt round_decimal(int64_t n, int64_t from, int64_t to) {
    return decimal_scale(n,from,to,1);
}

static OptInt parse_decimal(String *s, int64_t scale) {
    if (scale < 0 || scale > 18) return (OptInt){0};
    int negative = s->length && s->bytes[0] == '-';
    if (s->length == (size_t)negative) return (OptInt){0};
    int point = 0;
    int64_t n = 0, places = 0;
    for (size_t i=negative; i<s->length; ++i) {
        if (s->bytes[i] == '.') {
            if (point || i == (size_t)negative || i+1 == s->length) return (OptInt){0};
            point = 1;
            continue;
        }
        int d = s->bytes[i]-'0';
        if (d < 0 || d > 9) return (OptInt){0};
        if (point && places == scale) {
            if (d) return (OptInt){0};
            continue;
        }
        places += point;
        if (__builtin_mul_overflow(n,10,&n) ||
            __builtin_add_overflow(n,negative ? -d : d,&n)) return (OptInt){0};
    }
    return rescale_exact(n,places,scale);
}
