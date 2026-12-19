// IR: base
// Embedded in generated C. A zero count denotes immortal static storage.
typedef struct String String;
struct String {
    size_t refs;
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
static size_t arc_live, arc_allocations;
#endif

#ifdef ARNIE_ARC_STATS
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

// A renamed entry point can report exported calls and successful storage
// requests to its embedding host. Ordinary programs have no observer.
#ifdef main
#define ARNIE_OBSERVER_NAME_(n) n ## _observe
#define ARNIE_OBSERVER_NAME(n) ARNIE_OBSERVER_NAME_(n)
#define ARNIE_OBSERVER ARNIE_OBSERVER_NAME(main)
void (*ARNIE_OBSERVER)(const char *,size_t) = NULL;
#define ARNIE_ENTER(fn) do { if (ARNIE_OBSERVER) ARNIE_OBSERVER(fn,0); } while (0)
static inline void *arnie_request(void *p,size_t n) {
    if (p && n && ARNIE_OBSERVER) ARNIE_OBSERVER(NULL,n);
    return p;
}
#else
#define ARNIE_ENTER(fn) ((void)0)
#define arnie_request(p,n) (p)
#endif

// IR: arc
static void arc_owned(String *s, int retain) {
#ifdef ARNIE_ARC_STATS
    if (retain) ++arc_retains; else ++arc_releases;
#endif
    if (retain) {
        if (s->refs==SIZE_MAX) abort();
        ++s->refs;
        return;
    }
    if (--s->refs) return;
#ifdef ARC_FREE
    ARC_FREE(s->bytes);
#endif
#ifdef ARNIE_ARC_STATS
    String *p=s->prev, *n=s->next;
    if (p) p->next=n; else arc_head=n;
    if (n) n->prev=p;
    arc_bytes-=s->size;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
    --arc_live;
#endif
    free(s);
}
static inline void arc(String *s, int retain) {
    if (s->refs) arc_owned(s,retain);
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
// IR: same
static int same(String *a, String *b) {
    return a->length==b->length && (!a->length || a->bytes==b->bytes ||
        (*a->bytes==*b->bytes && !memcmp(a->bytes,b->bytes,a->length)));
}

// IR: concat
#ifdef ARNIE_ARC_STATS
static String *build_string(const Part *parts, size_t count,
        int line,int column,size_t start,size_t end) {
#else
#define build_string(parts,count,...) join_strings(parts,count)
static String *join_strings(const Part *parts, size_t count) {
#endif
    size_t len=0, pos=0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        if (n > SIZE_MAX - len || n > INT64_MAX - len) abort();
        len += n;
    }
    if (len > SIZE_MAX - sizeof(String) - 1) abort();
    size_t size = sizeof(String) + len + 1;
    String *s = arnie_request(malloc(size),size);
    if (!s) abort();
    char *p = (char *)(s+1);
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        memcpy(p+pos,parts[i].bytes,n);
        pos += n;
    }
    p[pos] = 0;
    *s = (String){.refs=1,.bytes=p,.length=pos};
#ifdef ARNIE_ARC_STATS
    s->line=line; s->column=column;
    s->start=start; s->end=end; s->size=size;
    arc_bytes += size;
    s->next = arc_head;
    if (arc_head) arc_head->prev = s;
    arc_head = s;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
    ++arc_live;
    ++arc_allocations;
#endif
    return s;
}

#define concat(a,b,...) build_string(((Part[]){view(a),view(b)}),2,__VA_ARGS__)
