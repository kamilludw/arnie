static String *quote_string(String *s, int line, int column, size_t start, size_t end) {
    if (s->length > (SIZE_MAX-2)/2) abort();
    char *buf = malloc(2*s->length+2);
    if (!buf) abort();
    size_t n = 0;
    buf[n++] = '"';
    for (size_t i=0; i<s->length; ++i) {
        char c = s->bytes[i];
        const char *p = memchr(literal_bytes,c,sizeof literal_bytes-1);
        if (p) {
            buf[n++] = '\\';
            c = literal_codes[p-literal_bytes];
        }
        buf[n++] = c;
    }
    buf[n++] = '"';
    Part out = {buf,n};
    String *result = build_string(&out,1,line,column,start,end);
    free(buf);
    return result;
}

static OptString unquote_string(String *s, int line, int column, size_t start, size_t end) {
    if (s->length < 2 || s->bytes[0] != '"' || s->bytes[s->length-1] != '"')
        return (OptString){0};
    char *buf = malloc(s->length-1);
    if (!buf) abort();
    size_t n = 0;
    String *result = NULL;
    for (size_t i=1; i<s->length-1; ++i) {
        char c = s->bytes[i];
        if (!c || c == '"' || c == '\n' || c == '\r') goto done;
        if (c == '\\') {
            if (++i == s->length-1) goto done;
            int decoded = literal_decode(s->bytes[i]);
            if (decoded < 0) goto done;
            c = (char)decoded;
        }
        buf[n++] = c;
    }
    Part out = {buf,n};
    result = build_string(&out,1,line,column,start,end);
done:
    free(buf);
    return (OptString){result != NULL,result};
}
