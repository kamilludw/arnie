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

// IR: -
// Only generated entry points and real worker calls install a cache. Final
// release may run on another thread, so every block remains malloc storage.
#ifdef ARNIE_REUSE
static _Thread_local void **spare;
// Formatting can reenter the mixed driver before its outer call returns.
#define startSmall() void **outer=spare,*slots[72]={0}; spare=slots
#define finishSmall() drainSmall(outer)
static void drainSmall(void **previous) {
    for (size_t i=0; i<72; ++i) if (spare[i]) free(spare[i]);
    spare = previous;
}

static void *takeSmall(size_t n) {
    if (!spare || n<25 || n>96) return NULL;
    void *p = spare[n-25];
    spare[n-25] = NULL;
    return p;
}

static void dropSmall(void *p, size_t n) {
    if (spare && n>=25 && n<=96 && !spare[n-25]) spare[n-25] = p;
    else free(p);
}
#endif
// IR: base
#ifndef ARNIE_REUSE
#define startSmall() ((void)0)
#define finishSmall() ((void)0)
#define takeSmall(n) NULL
#define dropSmall(p,n) free(p)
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
        // Inline payloads have immutable length. Never infer the allocation
        // size of a growing buffer from its current length.
        if (s->bytes == (const char *)(s+1)) dropSmall(s,sizeof *s+s->length+1);
        else free(s);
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
    // Unsigned subtraction also covers INT64_MIN.
    uint64_t magnitude = n < 0 ? 0 - (uint64_t)n : (uint64_t)n;
    char *end = buf + 20, *p = end;
    *end = 0;
    do {
        *--p = (char)('0' + magnitude % 10);
        magnitude /= 10;
    } while (magnitude);
    if (n < 0) *--p = '-';
    return (Part){p,(size_t)(end - p)};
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
// Register only a finished allocation. No ARC link may survive realloc.
#ifdef ARNIE_ARC_STATS
static String *finish_string(String *s, char *p, size_t length, size_t size,
                             int line, int column, size_t start, size_t end) {
#else
#define finish_string(s,p,length,...) finish_bytes(s,p,length)
static String *finish_bytes(String *s, char *p, size_t length) {
#endif
    p[length] = 0;
    *s = (String){.refs=1,.bytes=p,.length=length};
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
    String *s = capacity ? NULL : takeSmall(size);
    if (!s) s = malloc(size);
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
    return finish_string(s,p,length,size,line,column,start,end);
}

#define concat(a,b,...) build_string(((Part[]){view(a),view(b)}),2,__VA_ARGS__)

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
