// IR: encode
// Encoding and valid decoding share immutable storage with the caller.
static String *encode(String *s) {
    arc(s,1);
    return s;
}
// IR: length
static int64_t byte_length(String *s) { return (int64_t)s->length; }
// IR: unicode
static int64_t codepoints(String *s) {
    return utf8_length((const unsigned char *)s->bytes,s->length);
}
// IR: decode
static OptString decode(String *s) {
    if (codepoints(s) < 0) return (OptString){0};
    return (OptString){1,encode(s)};
}

// IR: bounds
static int64_t at_byte(String *s, int64_t i, uint64_t line) {
    if (i < 0 || i >= byte_length(s)) { bounds(line); return 0; }
    return (unsigned char)s->bytes[i];
}

// IR: site
#define SITE int line, int column, size_t start, size_t end
// IR: slice
static String *slice(String *s, int64_t lo, int64_t hi, uint64_t at, SITE) {
    if (lo < 0 || hi < lo || hi > byte_length(s)) { bounds(at); return NULL; }
    if (!lo && hi == byte_length(s)) {
        arc(s,1);
        return s;
    }
    if (lo == hi) return &empty_string;
    if (hi-lo == 1) return &byte_strings[(unsigned char)s->bytes[lo]];
    Part part = {s->bytes+lo,(size_t)(hi-lo)};
    return build_string(&part,1,line,column,start,end);
}
// IR: octet
static String *octet(int64_t n, uint64_t at, SITE) {
    if (n < 0 || n > 255) { bounds(at); return NULL; }
    return &byte_strings[n];
}
// IR: from_int
static String *from_int(int64_t n, SITE) {
    char buf[21];
    Part part = decimal(buf,n);
    return build_string(&part,1,line,column,start,end);
}
// Compiler and native programs retain the C startup locale.
// IR: float
static Part float_part(char *buf, double x) {
    if (isnan(x)) return text_part("nan");
    if (isinf(x)) return text_part(x < 0 ? "-inf" : "inf");
    int n = snprintf(buf,32,"%.17g",x);
    if (n < 0 || n >= 32) abort();
    return (Part){buf,(size_t)n};
}
// IR: from_float
static String *from_float(double x, SITE) {
    char buf[32];
    Part part = float_part(buf,x);
    return build_string(&part,1,line,column,start,end);
}
// IR: site
#undef SITE
// IR: to_float

static double to_float(int64_t n) { return (double)n; }
// IR: to_int
static OptInt to_int(double x) {
    // INT64_MAX rounds up to 2^63. Check the exclusive bound before casting.
    if (x >= -0x1p63 && x < 0x1p63) return (OptInt){1,(int64_t)x};
    return (OptInt){0};
}

// IR: parse_int
static OptInt parse_int(String *s) {
    int negative = s->length && s->bytes[0] == '-';
    if (s->length == (size_t)negative) return (OptInt){0};
    int64_t n = 0;
    for (size_t i=negative; i<s->length; ++i) {
        int d = s->bytes[i]-'0';
        if (d < 0 || d > 9 || __builtin_mul_overflow(n,10,&n) ||
            __builtin_add_overflow(n,negative ? -d : d,&n)) return (OptInt){0};
    }
    return (OptInt){1,n};
}

// IR: -
static int has_prefix(const String *s, const String *q) {
    return !q->length || (q->length <= s->length && !memcmp(s->bytes,q->bytes,q->length));
}

static int has_suffix(const String *s, const String *q) {
    return !q->length || (q->length <= s->length &&
        !memcmp(s->bytes + (s->length - q->length),q->bytes,q->length));
}
