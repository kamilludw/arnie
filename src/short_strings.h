// IR: site
// Fixed, immortal results. Each byte, including zero, has a separate terminator.
// Keep these out of general builders that may need writable storage.
static String empty_string = {.bytes=""};
#define SHORT_BYTE(n) {.bytes=(const char *)(const unsigned char[]){n,0},.length=1}
#define SHORT_FOUR(n) SHORT_BYTE(n),SHORT_BYTE(n+1),SHORT_BYTE(n+2),SHORT_BYTE(n+3)
#define SHORT_ROW(n) SHORT_FOUR(n),SHORT_FOUR(n+4),SHORT_FOUR(n+8),SHORT_FOUR(n+12)
static String byte_strings[256] = {
    SHORT_ROW(0), SHORT_ROW(16), SHORT_ROW(32), SHORT_ROW(48),
    SHORT_ROW(64), SHORT_ROW(80), SHORT_ROW(96), SHORT_ROW(112),
    SHORT_ROW(128), SHORT_ROW(144), SHORT_ROW(160), SHORT_ROW(176),
    SHORT_ROW(192), SHORT_ROW(208), SHORT_ROW(224), SHORT_ROW(240)
};
#undef SHORT_ROW
#undef SHORT_FOUR
#undef SHORT_BYTE

// IR: slice
static String *slice(String *s, int64_t lo, int64_t hi, uint64_t at, int line, int column, size_t start, size_t end) {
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
static String *octet(int64_t n, uint64_t at, int line, int column, size_t start, size_t end) {
    if (n < 0 || n > 255) { bounds(at); return NULL; }
    return &byte_strings[n];
}
