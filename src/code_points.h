// String already guarantees complete, well-formed UTF-8.
static uint32_t next_scalar(const unsigned char *bytes, size_t *i) {
    uint32_t cp = bytes[(*i)++];
    if (cp < 128) return cp;
    int n = cp < 224 ? 1 : cp < 240 ? 2 : 3;
    cp &= 63u >> n;
    while (n--) cp = (cp << 6) | (bytes[(*i)++] & 63);
    return cp;
}

static List code_points(String *s) {
    List result = {0};
    for (size_t i=0; i<s->length;) {
        int64_t value = next_scalar((const unsigned char *)s->bytes,&i);
        List next = list_append(result,&value,sizeof value,SCALAR_INT);
        arcList(result,0);
        result = next;
    }
    return result;
}

// Validate signed values before narrowing or allocating the UTF-8 buffer.
static OptString from_code_points(List xs, int line, int column, size_t start, size_t end) {
    const int64_t *items = xs.length ? (const int64_t *)xs.store->items : NULL;
    size_t length = 0;
    for (int64_t i=0; i<xs.length; ++i) {
        int64_t cp = items[i];
        if (cp < 0 || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff))
            return (OptString){0};
        // At most four bytes per eight-byte list item.
        length += cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4;
    }
    unsigned char *buf = malloc(length+1);
    if (!buf) abort();
    size_t n = 0;
    for (int64_t i=0; i<xs.length; ++i) {
        uint32_t cp = (uint32_t)items[i];
        if (cp < 0x80) {
            buf[n++] = cp;
            continue;
        }
        if (cp < 0x800) {
            buf[n++] = 0xc0 | (cp >> 6);
        } else {
            if (cp < 0x10000) {
                buf[n++] = 0xe0 | (cp >> 12);
            } else {
                buf[n++] = 0xf0 | (cp >> 18);
                buf[n++] = 0x80 | ((cp >> 12) & 63);
            }
            buf[n++] = 0x80 | ((cp >> 6) & 63);
        }
        buf[n++] = 0x80 | (cp & 63);
    }
    Part out = {(const char *)buf,n};
    String *result = build_string(&out,1,line,column,start,end);
    free(buf);
    return (OptString){1,result};
}
