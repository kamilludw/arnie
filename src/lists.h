// IR: lists
// Generated runtime. Values carry their own visible prefix length.
// Each initialized element belongs to exactly one backing allocation.
typedef struct {
    RefCount refs;
    size_t used, capacity, width;
    int type;
    unsigned char *items;
} Storage;
typedef struct { Storage *store; int64_t length; } List;

#ifdef ARNIE_LIST_STATS
#ifdef ARNIE_HTTP_THREADS
static _Atomic size_t list_copied_bytes, list_capacity_changes;
#else
static size_t list_copied_bytes, list_capacity_changes;
#endif
#endif

static void arcList(List a, int retain) {
    Storage *s = a.store;
    // Static scalar literals have zero references and never qualify for in-place updates.
    if (!s || !s->refs) return;
    if (retain) {
        if (s->refs++ == SIZE_MAX) abort();
    } else if (!--s->refs) {
        while (s->used) element_arc(s->type,s->items + --s->used*s->width,0);
        free(s->items);
        free(s);
    }
}

// Reserve the first three growth steps together for small elements.
// Logical capacity still controls append, exact copies and list statistics.
static size_t list_slots(size_t capacity, size_t width) {
    return width <= 8 && capacity < 7 ? 7 : capacity;
}

static List list_copy(List a, int64_t lo, int64_t hi, size_t capacity, size_t width, int type) {
    if (!capacity) return (List){0};
    if (capacity > SIZE_MAX/width) abort();
    Storage *s = malloc(sizeof *s);
    if (!s) abort();
    *s = (Storage){1,(size_t)(hi-lo),capacity,width,type,malloc(list_slots(capacity,width)*width)};
    if (!s->items) abort();
#ifdef ARNIE_LIST_STATS
    ++list_capacity_changes;
    list_copied_bytes += s->used*width;
#endif
    if (s->used) memcpy(s->items,a.store->items + lo*width,s->used*width);
    for (size_t i=0; i<s->used; ++i) element_arc(type,s->items+i*width,1);
    return (List){s,hi-lo};
}

static List list_extend(List a, void *item, size_t width, int type, int consume) {
    List old = a;
    if (a.length == INT64_MAX || (uint64_t)a.length >= SIZE_MAX/width) abort();
    size_t n = (size_t)a.length;
    Storage *s = a.store;
    size_t capacity = n < SIZE_MAX/width/2 ? 2*n+1 : n+1;
    // A sole remaining shorter prefix can still have initialized slots after it.
    if (s && s->refs == 1 && n == s->used) {
        if (n == s->capacity) {
            if (capacity > list_slots(n,width)) {
                unsigned char *items = realloc(s->items,capacity*width);
                if (!items) abort();
                s->items = items;
            }
            s->capacity = capacity;
#ifdef ARNIE_LIST_STATS
            ++list_capacity_changes;
#endif
        }
        if (!consume) arcList(a,1);
    } else {
        a = list_copy(a,0,a.length,capacity,width,type);
        s = a.store;
    }
    memcpy(s->items+n*width,item,width);
    element_arc(type,item,1);
    if (consume && old.store != s) arcList(old,0);
    ++s->used;
    ++a.length;
    return a;
}

static List list_append(List a, void *item, size_t width, int type) {
    return list_extend(a,item,width,type,0);
}

// The emitter checks the index and materializes item before entering here.
static List list_put(List a, int64_t index, void *item, int replace) {
    Storage *s = a.store;
    if (replace && s->refs == 1) arcList(a,1);
    else {
        a = list_copy(a,0,a.length,a.length,s->width,s->type);
        s = a.store;
    }
    void *slot = s->items + index*s->width;
    // The replacement can borrow the element being dropped.
    element_arc(s->type,item,1);
    element_arc(s->type,slot,0);
    memcpy(slot,item,s->width);
    return a;
}

// IR: -
// Only a checked slice assigned directly back to its source may drop slots.
static List list_reassign(List a, int64_t lo, int64_t hi) {
    Storage *s = a.store;
    if (!s) return (List){0};
    if (lo || hi == a.length || s->refs != 1 || s->used != (size_t)a.length)
        return list_copy(a,lo,hi,hi-lo,s->width,s->type);
    while (s->used > (size_t)hi) element_arc(s->type,s->items + --s->used*s->width,0);
    a.length = hi;
    arcList(a,1);
    return a;
}
