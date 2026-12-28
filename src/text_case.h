static int case_kind(uint32_t cp) {
    size_t lo = 0, hi = sizeof case_ranges / sizeof *case_ranges;
    while (lo < hi) {
        size_t mid = (lo+hi)/2;
        if (cp < case_ranges[mid].lo) hi = mid;
        else if (cp > case_ranges[mid].hi) lo = mid+1;
        else return case_ranges[mid].kind;
    }
    return CASE_OTHER;
}

static int case_followed(const unsigned char *bytes, size_t i, size_t length) {
    while (i < length) {
        int kind = case_kind(next_scalar(bytes,&i));
        if (kind != CASE_SKIP) return kind == CASE_LETTER;
    }
    return 0;
}

static const CaseMap *case_lookup(uint32_t cp, const CaseMap *map, size_t hi) {
    size_t lo = 0;
    while (lo < hi) {
        size_t mid = (lo+hi)/2;
        if (cp < map[mid].cp) hi = mid;
        else if (cp > map[mid].cp) lo = mid+1;
        else return &map[mid];
    }
    return NULL;
}

static String *text_case(String *s, int lower, int line, int column, size_t start, size_t end) {
    const unsigned char *bytes = (const unsigned char *)s->bytes;
    const CaseMap *map = lower ? case_lower : case_upper;
    size_t count = (lower ? sizeof case_lower : sizeof case_upper) / sizeof *map;
    // The generator checks the maximum UTF-8 expansion per scalar.
    if (s->length > SIZE_MAX/3) abort();
    unsigned char *buf = malloc(s->length ? 3*s->length : 1);
    if (!buf) abort();
    size_t n = 0;
    int preceded = 0;
    for (size_t i=0; i<s->length;) {
        size_t from = i;
        uint32_t cp = next_scalar(bytes,&i);
        // Evaluate Final_Sigma on the original input. A lookahead stops
        // no later than the next sigma, so successive scans are disjoint.
        if (lower && cp == 0x3a3 && preceded && !case_followed(bytes,i,s->length)) {
            buf[n++] = 0xcf;
            buf[n++] = 0x82;
        } else {
            const CaseMap *m = case_lookup(cp,map,count);
            size_t width = m ? m->length : i-from;
            memcpy(buf+n,m ? m->bytes : bytes+from,width);
            n += width;
        }
        if (lower) {
            int kind = case_kind(cp);
            if (kind != CASE_SKIP) preceded = kind == CASE_LETTER;
        }
    }
    Part out = {(const char *)buf,n};
    String *result = build_string(&out,1,line,column,start,end);
    free(buf);
    return result;
}

static String *text_lower(String *s, int line, int column, size_t start, size_t end) {
    return text_case(s,1,line,column,start,end);
}

static String *text_upper(String *s, int line, int column, size_t start, size_t end) {
    return text_case(s,0,line,column,start,end);
}
