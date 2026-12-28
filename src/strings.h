// IR: base
// Embedded in generated C. A zero count denotes immortal static storage.
#ifdef ARNIE_PARALLEL
typedef _Atomic size_t RefCount;
#else
typedef size_t RefCount;
#endif
typedef struct String String;
struct String {
    RefCount refs;
    const char *bytes;
    size_t length;
#ifdef ARNIE_ARC_STATS
    String *prev, *next;
    size_t size, start, end;
    int line, column;
#endif
};

// Embedders renaming main retain access to the two original private counters.
#if defined(ARNIE_ARC_STATS) || defined(main)
#ifdef ARNIE_HTTP_THREADS
static _Atomic size_t arc_live, arc_allocations;
#else
static size_t arc_live, arc_allocations;
#endif
#endif

#ifdef ARNIE_ARC_STATS
#ifdef ARNIE_HTTP_THREADS
static pthread_mutex_t arcLock = PTHREAD_MUTEX_INITIALIZER;
#define ARC_LOCK() pthread_mutex_lock(&arcLock)
#define ARC_UNLOCK() pthread_mutex_unlock(&arcLock)
#else
#define ARC_LOCK() ((void)0)
#define ARC_UNLOCK() ((void)0)
#endif
static size_t arc_bytes, arc_retains, arc_releases;
static String *arc_head;

static int arc_report(void) {
    for (String *s = arc_head; s; s = s->next)
        fprintf(stderr,"ARC leak %d:%d [%zu,%zu) refs=%zu bytes=%zu%c",
                s->line,s->column,s->start,s->end,s->refs,s->size,10);
    fprintf(stderr,"ARC allocations=%zu live=%zu live_bytes=%zu retains=%zu releases=%zu%c",
            arc_allocations,arc_live,arc_bytes,arc_retains,arc_releases,10);
    return arc_live != 0;
}
#endif

// IR: arc
static void arc(String *s, int retain) {
    // A transferred record leaves null string and bytes fields at cleanup.
    if (!s || !s->refs) return;
#ifdef ARNIE_ARC_STATS
    ARC_LOCK();
    if (retain) ++arc_retains;
    else ++arc_releases;
#endif
    if (retain) {
        if (s->refs++ == SIZE_MAX) abort();
    } else if (!--s->refs) {
#ifdef ARC_FREE
        ARC_FREE(s->bytes);
#endif
#ifdef ARNIE_ARC_STATS
        if (s->prev) s->prev->next = s->next;
        else arc_head = s->next;
        if (s->next) s->next->prev = s->prev;
        arc_bytes -= s->size;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
        --arc_live;
#endif
        free(s);
    }
#ifdef ARNIE_ARC_STATS
    ARC_UNLOCK();
#endif
}

// IR: part
typedef struct { const char *bytes; size_t length; } Part;
// IR: concat
static Part view(String *s) { return (Part){s->bytes,s->length}; }
// IR: float
static Part text_part(const char *s) { return (Part){s,strlen(s)}; }
// IR: decimal
static Part decimal(char *buf, int64_t n) {
    int len = snprintf(buf,21,"%lld",(long long)n);
    if (len < 0 || len >= 21) abort();
    return (Part){buf,(size_t)len};
}
// IR: order
static int string_order(const String *a, const String *b) {
    size_t n = a->length < b->length ? a->length : b->length;
    int cmp = memcmp(a->bytes,b->bytes,n);
    if (cmp) return cmp;
    return (a->length > b->length) - (a->length < b->length);
}

// IR: same
static int same(String *a, String *b) {
    return a->length == b->length && !memcmp(a->bytes,b->bytes,a->length);
}

// IR: concat
#ifdef ARNIE_ARC_STATS
#define build_string(parts,count,...) join_strings(parts,count,0,__VA_ARGS__)
static String *join_strings(const Part *parts, size_t count, size_t capacity,
                            int line, int column, size_t start, size_t end) {
#else
#define build_string(parts,count,...) join_strings(parts,count,0)
static String *join_strings(const Part *parts, size_t count, size_t capacity) {
#endif
    size_t length = 0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        if (n > SIZE_MAX - length || n > INT64_MAX - length) abort();
        length += n;
    }
    if (length > SIZE_MAX - sizeof(String) - 1) abort();
    // Only growing buffers have a capacity word between header and payload.
    if (capacity > SIZE_MAX - sizeof(String) - sizeof(size_t) - 1) capacity = 0;
    size_t size = sizeof(String) + (capacity ? sizeof(size_t) + capacity : length) + 1;
    String *s = malloc(size);
    if (!s) abort();
    char *p = (char *)(s+1);
    if (capacity) {
        if (length > capacity) abort();
        *(size_t *)(s+1) = capacity;
        p += sizeof(size_t);
    }
    size_t offset = 0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        memcpy(p+offset,parts[i].bytes,n);
        offset += n;
    }
    p[offset] = 0;
    *s = (String){.refs=1,.bytes=p,.length=offset};
#ifdef ARNIE_ARC_STATS
    s->line = line;
    s->column = column;
    s->start = start;
    s->end = end;
    s->size = size;
    ARC_LOCK();
    arc_bytes += size;
    s->next = arc_head;
    if (arc_head) arc_head->prev = s;
    arc_head = s;
    ARC_UNLOCK();
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
    ++arc_live;
    ++arc_allocations;
#endif
    return s;
}

#define concat(a,b,...) build_string(((Part[]){view(a),view(b)}),2,__VA_ARGS__)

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

// IR: -
static String *append_bytes(String *a, String *b, int line, int column, size_t start, size_t end) {
    if (b->length > INT64_MAX-a->length || b->length > SIZE_MAX-a->length) abort();
    size_t length = a->length + b->length;
    if (a->refs == 1 && a->bytes != (const char *)(a+1) && length <= *(size_t *)(a+1)) {
        char *p = (char *)a->bytes;
        memmove(p+a->length,b->bytes,b->length);
        p[length] = 0;
        a->length = length;
        arc(a,1);
        return a;
    }
    size_t capacity = length;
    if (a->length <= SIZE_MAX/2 && 2*a->length > length) capacity = 2*a->length;
    Part parts[] = {view(a),view(b)};
#ifdef ARNIE_ARC_STATS
    return join_strings(parts,2,capacity,line,column,start,end);
#else
    return join_strings(parts,2,capacity);
#endif
}
