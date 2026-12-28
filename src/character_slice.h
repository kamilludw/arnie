// Walk complete UTF-8 scalars only as far as the requested upper boundary.
static String *character_slice(String *s, int64_t lo, int64_t hi, uint64_t at,
                               int line, int column, size_t start, size_t end) {
    size_t begin = 0, offset = 0;
    if (lo < 0 || hi < lo) goto invalid;
    for (int64_t i=0; i<hi; ++i) {
        if (offset == s->length) goto invalid;
        next_scalar((const unsigned char *)s->bytes,&offset);
        if (i+1 == lo) begin = offset;
    }
    return slice(s,(int64_t)begin,(int64_t)offset,at,line,column,start,end);
invalid:
    characterBounds(at);
    return NULL;
}
