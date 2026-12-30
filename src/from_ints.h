static String *from_ints(List xs, uint64_t at, int line, int column, size_t start, size_t end) {
    if (!xs.length) return &empty_string;
    const int64_t *items = (const int64_t *)xs.store->items;
    if (xs.length == 1) return octet(items[0],at,line,column,start,end);

    // One byte per eight-byte list slot, with room for the header and terminator.
    size_t size = sizeof(String) + xs.length + 1;
    String *s = takeSmall(size);
    if (!s) s = malloc(size);
    if (!s) abort();
    unsigned char *out = (unsigned char *)(s+1);
    for (int64_t i=0; i<xs.length; ++i) {
        int64_t n = items[i];
        if (n < 0 || n > 255) {
            dropSmall(s,size);
            bounds(at);
            return NULL;
        }
        out[i] = (unsigned char)n;
    }
    return finish_string(s,(char *)out,xs.length,size,line,column,start,end);
}
