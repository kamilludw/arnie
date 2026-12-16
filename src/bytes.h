// Encoding and valid decoding share immutable storage with the caller.
static String *encode(String *s) {
    arc(s,1);
    return s;
}
static int64_t byte_length(String *s) { return (int64_t)s->length; }
static int64_t codepoints(String *s) {
    return utf8_length((const unsigned char *)s->bytes,s->length);
}
static OptString decode(String *s) {
    if (codepoints(s) < 0) return (OptString){0};
    return (OptString){1,encode(s)};
}

static int64_t at_byte(String *s, int64_t i, int line) {
    if (i < 0 || i >= byte_length(s)) bounds(line);
    return (unsigned char)s->bytes[i];
}

#define SITE int line, int column, size_t start, size_t end
static String *slice(String *s, int64_t lo, int64_t hi, int at, SITE) {
    if (lo < 0 || hi < lo || hi > byte_length(s)) bounds(at);
    Part part = {s->bytes+lo,(size_t)(hi-lo)};
    return build_string(&part,1,line,column,start,end);
}
static String *octet(int64_t n, int at, SITE) {
    if (n < 0 || n > 255) bounds(at);
    unsigned char c = (unsigned char)n;
    Part part = {(const char *)&c,1};
    return build_string(&part,1,line,column,start,end);
}
static String *from_int(int64_t n, SITE) {
    char buf[21];
    Part part = decimal(buf,n);
    return build_string(&part,1,line,column,start,end);
}
#undef SITE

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
