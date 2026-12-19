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
