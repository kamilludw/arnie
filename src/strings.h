// Embedded in generated C. A zero count denotes immortal static storage.
typedef struct String String;
struct String {
    size_t refs;
    const char *bytes;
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

static void arc(String *s, int retain) {
    if (!s->refs) return;
#ifdef ARNIE_ARC_STATS
    if (retain) ++arc_retains;
    else ++arc_releases;
#endif
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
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
}

#ifdef ARNIE_ARC_STATS
static String *build_string(const char **parts, size_t count,
                            int line, int column, size_t start, size_t end) {
#else
#define build_string(parts,count,...) join_strings(parts,count)
static String *join_strings(const char **parts, size_t count) {
#endif
    size_t size = sizeof(String) + 1;
    for (size_t i=0; i<count; ++i) {
        size_t n = strlen(parts[i]);
        if (n > SIZE_MAX - size) abort();
        size += n;
    }
    String *s = malloc(size);
    if (!s) abort();
    char *p = (char *)(s+1);
    size_t offset = 0;
    for (size_t i=0; i<count; ++i) {
        size_t n = strlen(parts[i]);
        memcpy(p+offset,parts[i],n);
        offset += n;
    }
    p[offset] = 0;
    *s = (String){.refs=1,.bytes=p};
#ifdef ARNIE_ARC_STATS
    s->line = line;
    s->column = column;
    s->start = start;
    s->end = end;
    s->size = size;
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

#define concat(a,b,...) build_string(((const char *[]){(a)->bytes,(b)->bytes}),2,__VA_ARGS__)
