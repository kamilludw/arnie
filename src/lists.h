// IR: lists
// Generated runtime. Values carry their own visible prefix length.
// Each initialized element belongs to exactly one backing allocation.
typedef struct {
    size_t refs, used, capacity, width;
    int type;
    unsigned char *items;
} Storage;
typedef struct { Storage *store; int64_t length; } List;

#ifdef ARNIE_LIST_STATS
static size_t list_copied_bytes, list_capacity_changes;
#endif

static void arcList(List a, int retain) {
    Storage *s = a.store;
    if (!s) return;
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
        while (s->used) element_arc(s->type,s->items + --s->used*s->width,0);
        free(s->items);
        free(s);
    }
}

static List list_copy(List a, int64_t lo, int64_t hi, size_t capacity, size_t width, int type) {
    if (!capacity) return (List){0};
    if (capacity > SIZE_MAX/width) abort();
    Storage *s = arnie_request(malloc(sizeof *s),sizeof *s);
    if (!s) abort();
    *s = (Storage){1,(size_t)(hi-lo),capacity,width,type,arnie_request(malloc(capacity*width),capacity*width)};
    if (!s->items) abort();
#ifdef ARNIE_LIST_STATS
    ++list_capacity_changes;
    list_copied_bytes += s->used*width;
#endif
    if (s->used) memcpy(s->items,a.store->items + lo*width,s->used*width);
    for (size_t i=0; i<s->used; ++i) element_arc(type,s->items+i*width,1);
    return (List){s,hi-lo};
}

// Limit unused space once the initialized prefix reaches 256 KiB.
// The caller has already checked that one more element fits.
static size_t list_growth(size_t n, size_t width) {
    size_t extra = n*width >= 256*1024 ? n/2 : n;
    return extra < SIZE_MAX/width-n ? n+extra+1 : n+1;
}

static List list_append(List a, void *item, size_t width, int type) {
    if (a.length == INT64_MAX || (uint64_t)a.length >= SIZE_MAX/width) abort();
    size_t n = (size_t)a.length;
    Storage *s = a.store;
    // A sole remaining shorter prefix can still have initialized slots after it.
    if (s && s->refs == 1 && n == s->used) {
        if (n == s->capacity) {
            size_t capacity = list_growth(n,width);
            unsigned char *items = arnie_request(realloc(s->items,capacity*width),capacity*width);
            if (!items) abort();
            s->items = items;
            s->capacity = capacity;
#ifdef ARNIE_LIST_STATS
            ++list_capacity_changes;
#endif
        }
        arcList(a,1);
    } else {
        a = list_copy(a,0,a.length,list_growth(n,width),width,type);
        s = a.store;
    }
    memcpy(s->items+n*width,item,width);
    element_arc(type,item,1);
    ++s->used;
    ++a.length;
    return a;
}
