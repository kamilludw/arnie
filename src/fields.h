// Validate by subtraction before forming any index. Fields are unsigned.
static int field_fits(String *s, int64_t offset, int64_t width) {
    return width >= 1 && width <= 8 && offset >= 0 && offset <= byte_length(s)-width;
}

static OptInt read_field(String *s, int64_t offset, int64_t width, int little) {
    if (!field_fits(s,offset,width)) return (OptInt){0};
    uint64_t value = 0;
    for (int i=0; i<width; ++i) {
        int64_t at = offset + (little ? width-1-i : i);
        value = (value << 8) | (unsigned char)s->bytes[at];
    }
    if (value > INT64_MAX) return (OptInt){0};
    return (OptInt){1,(int64_t)value};
}

static OptBytes write_field(String *s, int64_t offset, int64_t width, int64_t value,
                            int little, int reuse, int line, int column, size_t start, size_t end) {
    if (!field_fits(s,offset,width) || value < 0) return (OptBytes){0};
    unsigned char field[8];
    for (int i=0; i<width; ++i) {
        field[little ? i : width-1-i] = (unsigned char)value;
        value >>= 8;
    }
    if (value) return (OptBytes){0};
    if (reuse && s->refs == 1) {
        memcpy((char *)s->bytes+offset,field,(size_t)width);
        arc(s,1);
        return (OptBytes){1,s};
    }
    size_t after = (size_t)(offset+width);
    Part parts[] = {{s->bytes,(size_t)offset}, {(const char *)field,(size_t)width},
                    {s->bytes+after,s->length-after}};
    return (OptBytes){1,build_string(parts,3,line,column,start,end)};
}

#define read_be(s,o,w) read_field(s,o,w,0)
#define read_le(s,o,w) read_field(s,o,w,1)
#define write_be(s,o,w,v,...) write_field(s,o,w,v,0,__VA_ARGS__)
#define write_le(s,o,w,v,...) write_field(s,o,w,v,1,__VA_ARGS__)

static String *write_varint(int64_t n, int line, int column, size_t start, size_t end) {
    uint64_t bits = (uint64_t)n << 1;
    if (n < 0) bits = ~bits;
    unsigned char data[10];
    size_t size = 0;
    do {
        unsigned char payload = bits & 127;
        bits >>= 7;
        data[size++] = payload | (bits ? 128 : 0);
    } while (bits);
    Part part = {(const char *)data,size};
    return build_string(&part,1,line,column,start,end);
}

typedef struct { OptInt r0; int64_t r1; } Varint;

static Varint read_varint(String *s, int64_t offset) {
    if (offset < 0 || offset >= byte_length(s)) return (Varint){0};
    uint64_t bits = 0;
    size_t left = s->length-(size_t)offset;
    for (size_t i=0; i<10 && i<left; ++i) {
        unsigned char byte = s->bytes[(size_t)offset+i];
        // Only bit 63 remains. A final zero group would be redundant.
        if ((i == 9 && byte != 1) || (i && !byte)) break;
        bits |= (uint64_t)(byte & 127) << (7*i);
        if (byte < 128) {
            int64_t half = (int64_t)(bits >> 1);
            return (Varint){{1,bits & 1 ? -1-half : half},(int64_t)i+1};
        }
    }
    return (Varint){0};
}

typedef Varint ScalarRead;

static ScalarRead read_scalar(String *s, int64_t offset, int final) {
    if (offset < 0 || offset >= byte_length(s)) return (ScalarRead){0};
    const unsigned char *p = (const unsigned char *)s->bytes + offset;
    size_t left = s->length - (size_t)offset;
    unsigned first = p[0];
    if (first < 128) return (ScalarRead){{1,first},1};
    const ScalarRead invalid = {{0},1};
    if (first < 0xc2 || first > 0xf4) return invalid;
    unsigned width = first < 0xe0 ? 2 : first < 0xf0 ? 3 : 4;
    unsigned cp = first & (127u >> width);
    for (unsigned i=1; i<width; ++i) {
        if (i == left) return final ? invalid : (ScalarRead){0};
        unsigned b = p[i];
        if ((b & 0xc0) != 0x80) return invalid;
        // Reject impossible prefixes before waiting for the remaining bytes.
        if (i == 1 && ((first == 0xe0 && b < 0xa0) || (first == 0xed && b >= 0xa0) ||
                       (first == 0xf0 && b < 0x90) || (first == 0xf4 && b >= 0x90)))
            return invalid;
        cp = (cp << 6) | (b & 63);
    }
    return (ScalarRead){{1,cp},width};
}
