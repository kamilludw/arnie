static size_t text_next(String *s, size_t i) {
    do ++i; while (i < s->length && (s->bytes[i] & 192) == 128);
    return i;
}

static List append_slice(int type, List result, String *s, size_t lo, size_t hi, int line, int column, size_t start, size_t end) {
    String *part = lo == hi ? &empty_string : slice(s,lo,hi,line,line,column,start,end);
    List next = list_append(result,&part,sizeof part,type);
    arc(part,0);
    arcList(result,0);
    return next;
}

// Count forward steps and failure links only in instrumented probes.
#ifdef ARNIE_MATCH_STATS
#ifdef ARNIE_HTTP_THREADS
static _Atomic size_t match_steps, match_bytes;
#else
static size_t match_steps, match_bytes;
#endif
#define MATCH_STEP() (++match_steps)
#else
#define MATCH_STEP() ((void)0)
#endif

static size_t match_advance(String *sep, const size_t *prefix, size_t j, char c) {
    MATCH_STEP();
    while (j && c != sep->bytes[j]) {
        MATCH_STEP();
        j = prefix[j-1];
    }
    return j + (c == sep->bytes[j]);
}

enum { SHORT_PATTERN = 16 };

static size_t *match_table(String *s, String *sep, int last) {
    size_t n = sep->length;
    if (n < 2 || n > s->length || (!last && n <= SHORT_PATTERN)) return NULL;
    if (n > SIZE_MAX/sizeof(size_t)) abort();
    size_t *prefix = malloc(n*sizeof *prefix);
    if (!prefix) abort();
#ifdef ARNIE_MATCH_STATS
    match_bytes += n*sizeof *prefix;
#endif
    prefix[0] = 0;
    for (size_t i=1; i<n; ++i)
        prefix[i] = match_advance(sep,prefix,prefix[i-1],sep->bytes[i]);
    return prefix;
}

// On a mismatch at j, every later start needs sep[j] at that same
// displacement. Limit probes when those bytes are densely interleaved.
static size_t match_short(String *s, String *sep, size_t from) {
    size_t n = sep->length;
    if (n == 1) {
        const char *p = memchr(s->bytes+from,sep->bytes[0],s->length-from);
        return p ? (size_t)(p-s->bytes) : SIZE_MAX;
    }
    size_t limit = s->length-n+1;
    for (int probes=0; probes<4 && from<limit; ++probes) {
        size_t j = 0;
        while (j<n && s->bytes[from+j] == sep->bytes[j]) ++j;
        if (j == n) return from;
        ++from;
        const char *p = memchr(s->bytes+from+j,sep->bytes[j],limit-from);
        if (!p) return SIZE_MAX;
        from = (size_t)(p-s->bytes)-j;
    }
    // Each comparison examines at most SHORT_PATTERN bytes.
    for (; from<limit; ++from)
        if (!memcmp(s->bytes+from,sep->bytes,n)) return from;
    return SIZE_MAX;
}

// KMP keeps the cursor moving forward even across overlapping matches.
static size_t match_position(String *s, String *sep, const size_t *prefix, size_t from, int last) {
    size_t n = sep->length;
    if (!n) return last ? s->length : from;
    if (n > s->length-from) return SIZE_MAX;
    if (!last && n <= SHORT_PATTERN) return match_short(s,sep,from);
    if (n == 1) {
        for (size_t i=s->length; i>from; --i)
            if (s->bytes[i-1] == sep->bytes[0]) return i-1;
        return SIZE_MAX;
    }
    size_t pos = SIZE_MAX;
    for (size_t i=from, j=0; i<s->length; ++i) {
        j = match_advance(sep,prefix,j,s->bytes[i]);
        if (j == n) {
            pos = i+1-n;
            if (!last) break;
            j = prefix[n-1];
        }
    }
    return pos;
}

static size_t search_position(String *s, String *sep, size_t from, int last) {
    size_t *prefix = match_table(s,sep,last);
    size_t pos = match_position(s,sep,prefix,from,last);
    free(prefix);
    return pos;
}

// Exact matches of valid UTF-8 begin on scalar boundaries. Only string
// search converts the matching prefix length to a code-point offset.
static OptInt text_search(String *s, String *needle) {
    size_t pos = search_position(s,needle,0,0);
    if (pos == SIZE_MAX) return (OptInt){0};
    return (OptInt){1,utf8_length((const unsigned char *)s->bytes,pos)};
}

static OptInt byte_search_from(String *s, String *sep, int64_t from) {
    if (from < 0 || (uint64_t)from > s->length || sep->length > s->length-(size_t)from)
        return (OptInt){0};
    size_t pos = search_position(s,sep,(size_t)from,0);
    return pos == SIZE_MAX ? (OptInt){0} : (OptInt){1,(int64_t)pos};
}

static OptInt byte_search(String *s, String *sep) {
    return byte_search_from(s,sep,0);
}

static OptInt byte_search_last(String *s, String *sep) {
    size_t pos = search_position(s,sep,0,1);
    return pos == SIZE_MAX ? (OptInt){0} : (OptInt){1,(int64_t)pos};
}

static List split_fields(int type, String *s, String *sep, int line, int column, size_t start, size_t end) {
    List result = {0};
    size_t *prefix = match_table(s,sep,0);
    size_t lo = 0;
    while (sep->length || lo < s->length) {
        size_t pos = sep->length ? match_position(s,sep,prefix,lo,0) :
                     type == TEXT_BYTES ? lo+1 : text_next(s,lo);
        size_t hi = pos == SIZE_MAX ? s->length : pos;
        result = append_slice(type,result,s,lo,hi,line,column,start,end);
        if (pos == SIZE_MAX) break;
        lo = hi + sep->length;
    }
    free(prefix);
    return result;
}

static List text_cut_pair(String *s, String *sep, int last, int line, int column, size_t start, size_t end) {
    size_t pos = search_position(s,sep,0,last);
    if (pos == SIZE_MAX) return (List){0};
    List result = append_slice(TEXT_STRING,(List){0},s,0,pos,line,column,start,end);
    return append_slice(TEXT_STRING,result,s,pos+sep->length,s->length,line,column,start,end);
}

static List text_cut(String *s, String *sep, int line, int column, size_t start, size_t end) {
    return text_cut_pair(s,sep,0,line,column,start,end);
}

static List text_cut_last(String *s, String *sep, int line, int column, size_t start, size_t end) {
    return text_cut_pair(s,sep,1,line,column,start,end);
}

static List byte_split(String *s, String *sep, int line, int column, size_t start, size_t end) {
    return split_fields(TEXT_BYTES,s,sep,line,column,start,end);
}

static List text_split(String *s, String *sep, int line, int column, size_t start, size_t end) {
    return split_fields(TEXT_STRING,s,sep,line,column,start,end);
}

// Collect borrowed parts, then allocate and copy the owned result once.
static Part *text_parts(size_t pairs) {
    if (pairs > (SIZE_MAX/sizeof(Part)-1)/2) abort();
    Part *parts = malloc((2*pairs+1)*sizeof *parts);
    if (!parts) abort();
    return parts;
}

static String *text_result(const Part *parts, size_t n, int line, int column, size_t start, size_t end) {
    String *result = &empty_string;
    for (size_t i=0; i<n; ++i) {
        if (!parts[i].length) continue;
        if (parts[i].length > 1 || result != &empty_string)
            return build_string(parts,n,line,column,start,end);
        result = &byte_strings[(unsigned char)parts[i].bytes[0]];
    }
    return result;
}

static String *text_replace(String *s, String *old, String *replacement, int line, int column, size_t start, size_t end) {
    if (same(old,replacement)) return encode(s);
    size_t *prefix = match_table(s,old,0);
    size_t matches = 0;
    if (!old->length) matches = (size_t)codepoints(s)+1;
    else {
        size_t pos = 0;
        while ((pos = match_position(s,old,prefix,pos,0)) != SIZE_MAX) {
            ++matches;
            pos += old->length;
        }
    }
    if (!matches) { free(prefix); return encode(s); }
    Part *parts = text_parts(matches);
    size_t lo = 0, n = 0;
    for (size_t i=0; i<matches; ++i) {
        size_t pos = old->length ? match_position(s,old,prefix,lo,0) : (i ? text_next(s,lo) : 0);
        parts[n++] = (Part){s->bytes+lo,pos-lo};
        parts[n++] = view(replacement);
        lo = pos + old->length;
    }
    free(prefix);
    parts[n++] = (Part){s->bytes+lo,s->length-lo};
    String *result = text_result(parts,n,line,column,start,end);
    free(parts);
    return result;
}

static String *text_join(List list, String *sep, int line, int column, size_t start, size_t end) {
    if (!list.length) return &empty_string;
    String **items = (String **)list.store->items;
    if (list.length == 1) return encode(items[0]);
    Part *parts = text_parts((size_t)list.length-1);
    size_t n = 0;
    for (int64_t i=0; i<list.length; ++i) {
        if (i) parts[n++] = view(sep);
        parts[n++] = view(items[i]);
    }
    String *result = text_result(parts,n,line,column,start,end);
    free(parts);
    return result;
}

static int text_space(char c) { return c == 32 || (c >= 9 && c <= 13); }

static String *text_trim(String *s, int line, int column, size_t start, size_t end) {
    size_t lo = 0, hi = s->length;
    while (lo < hi && text_space(s->bytes[lo])) ++lo;
    while (hi > lo && text_space(s->bytes[hi-1])) --hi;
    return slice(s,lo,hi,line,line,column,start,end);
}

// Unicode 17.0.0 PropList.txt, White_Space. Trim remains ASCII-only.
static int text_white_space(uint32_t cp) {
    if (cp < 128) return text_space((char)cp);
    return cp == 0x85 || cp == 0xA0 || cp == 0x1680 ||
           (cp >= 0x2000 && cp <= 0x200A) || cp == 0x2028 || cp == 0x2029 ||
           cp == 0x202F || cp == 0x205F || cp == 0x3000;
}

static List text_fields(String *s, int line, int column, size_t start, size_t end) {
    List result = {0};
    size_t lo = 0, i = 0;
    for (;;) {
        size_t hi = i;
        if (i < s->length && !text_white_space(next_scalar((const unsigned char *)s->bytes,&i)))
            continue;
        if (lo < hi) {
            String *part = slice(s,lo,hi,line,line,column,start,end);
            List next = list_append(result,&part,sizeof part,TEXT_STRING);
            arc(part,0);
            arcList(result,0);
            result = next;
        }
        if (hi == s->length) return result;
        lo = i;
    }
}
