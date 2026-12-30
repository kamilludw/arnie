// IR: lists
// IR has its own element tags.
#ifndef LIST_MANAGED
#define LIST_MANAGED(type) 1
#endif
#ifdef ARNIE_PARALLEL
#include <stdatomic.h>
#endif
typedef struct {
    RefCount refs, used;
    size_t capacity, width;
    int type;
    // items addresses the first live slot. Capacity counts from there.
    unsigned snapshots:1, head:31;
    unsigned char *items;
} Storage;
typedef struct { Storage *store; int64_t length; } List;

#ifdef ARNIE_LIST_STATS
#if defined(ARNIE_HTTP_THREADS) || defined(ARNIE_PARALLEL)
static _Atomic size_t list_copied_bytes, list_capacity_changes;
#else
static size_t list_copied_bytes, list_capacity_changes;
#endif
#endif

static void list_trim(Storage *s, size_t keep) {
    if (LIST_MANAGED(s->type)) {
        while (s->used > keep) element_arc(s->type,s->items + --s->used*s->width,0);
    } else s->used = keep;
}

// Keep the retain and non-final release small enough to inline.
static __attribute__((noinline)) void list_destroy(Storage *s) {
    list_trim(s,0);
    free(s->items - s->head*s->width);
    dropSmall(s,sizeof *s);
}

static void arcList(List a, int retain) {
    Storage *s = a.store;
    // Static literals have zero references.
    if (!s || !s->refs) return;
    if (retain) {
        if (s->refs++ == SIZE_MAX) abort();
    } else if (!--s->refs) list_destroy(s);
}

// Reserve three growth steps without changing logical capacity.
static size_t list_slots(size_t capacity, size_t width) {
    return width <= 8 && capacity < 7 ? 7 : capacity;
}

static List list_copy(List a, int64_t lo, int64_t hi, size_t capacity, size_t width, int type) {
    if (!capacity) return (List){0};
    if (capacity > SIZE_MAX/width) abort();
    Storage *s = takeSmall(sizeof *s);
    if (!s) s = malloc(sizeof *s);
    if (!s) abort();
    *s = (Storage){1,(size_t)(hi-lo),capacity,width,type,0,0,malloc(list_slots(capacity,width)*width)};
    if (!s->items) abort();
#ifdef ARNIE_LIST_STATS
    ++list_capacity_changes;
    list_copied_bytes += s->used*width;
#endif
    if (s->used) memcpy(s->items,a.store->items + lo*width,s->used*width);
    if (LIST_MANAGED(type))
        for (size_t i=0; i<s->used; ++i) element_arc(type,s->items+i*width,1);
    return (List){s,hi-lo};
}

// IR: lists
// Only a fork may share its spare tail. The caller holds an owner through
// initialization and returns the first List long enough to see this slot.
static int list_claim(Storage *s, size_t n) {
    if (!s->snapshots || n >= s->capacity) return 0;
#ifdef ARNIE_PARALLEL
    return atomic_compare_exchange_strong(&s->used,&n,n+1);
#else
    if (n != s->used) return 0;
    ++s->used;
    return 1;
#endif
}

// Move ownership with the bytes. The old slots outside used are now dead.
static void list_recenter(Storage *s, size_t n) {
    unsigned char *base = s->items - s->head*s->width;
    if (n) memmove(base,s->items,n*s->width);
#ifdef ARNIE_LIST_STATS
    list_copied_bytes += n*s->width;
#endif
    s->items = base;
    s->capacity += s->head;
    s->head = 0;
}

static inline void list_write(Storage *s, size_t n, void *item, size_t width, int type) {
    memcpy(s->items+n*width,item,width);
    if (LIST_MANAGED(type)) element_arc(type,item,1);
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
            // Reclaim the front at exhaustion. Grow if fewer than n slots
            // were reclaimed so a full FIFO does not move on every append.
            if (s->head) list_recenter(s,n);
            if (s->capacity-n < n && capacity > s->capacity) {
                if (capacity > list_slots(s->capacity,width)) {
                    unsigned char *items = realloc(s->items,capacity*width);
                    if (!items) abort();
                    s->items = items;
                }
                s->capacity = capacity;
#ifdef ARNIE_LIST_STATS
                ++list_capacity_changes;
#endif
            }
        }
        ++s->used;
    } else if (!s || !list_claim(s,n)) {
        a = list_copy(a,0,a.length,capacity,width,type);
        s = a.store;
        s->snapshots = old.store != NULL;
        ++s->used;
    }
    list_write(s,n,item,width,type);
    if (consume && old.store != s) arcList(old,0);
    if (!consume && old.store == s) arcList(a,1);
    ++a.length;
    return a;
}

static List list_append(List a, void *item, size_t width, int type) {
    return list_extend(a,item,width,type,0);
}

// The emitter checks the index first.
static List list_put(List a, int64_t index, void *item, int replace) {
    Storage *s = a.store;
    if (replace && s->refs == 1) arcList(a,1);
    else {
        a = list_copy(a,0,a.length,a.length,s->width,s->type);
        s = a.store;
    }
    void *slot = s->items + index*s->width;
    // The replacement can borrow the element being dropped.
    if (LIST_MANAGED(s->type)) {
        element_arc(s->type,item,1);
        element_arc(s->type,slot,0);
    }
    memcpy(slot,item,s->width);
    return a;
}

// IR: -
// Complete reassignment transfers a single owner. On a shared snapshot
// list_claim advances used itself, even if the other owners then disappear.
static inline List list_push(List a, void *item, size_t width, int type) {
    Storage *s = a.store;
    uint64_t n = a.length;
    if (s && n < s->capacity && n < INT64_MAX && n < SIZE_MAX/width) {
        if (s->refs == 1 && n == s->used) ++s->used;
        else if (!list_claim(s,n)) goto slow;
        list_write(s,n,item,width,type);
        ++a.length;
        return a;
    }
slow:
    return list_extend(a,item,width,type,1);
}

// Direct slice assignment only.
static List list_reassign(List a, int64_t lo, int64_t hi) {
    Storage *s = a.store;
    if (!s) return (List){0};
    if (s->refs != 1 || s->used != (size_t)a.length ||
        (lo ? hi != a.length || lo > INT32_MAX-s->head : hi == a.length))
        return list_copy(a,lo,hi,hi-lo,s->width,s->type);
    if (lo) {
        if (LIST_MANAGED(s->type))
            for (int64_t i=0; i<lo; ++i) element_arc(s->type,s->items+i*s->width,0);
        s->items += lo*s->width;
        s->head += lo;
        s->capacity -= lo;
        s->used -= lo;
    } else list_trim(s,(size_t)hi);
    a.length = hi-lo;
    if (!a.length && s->head) list_recenter(s,0);
    arcList(a,1);
    return a;
}

// Native constructors check both lengths before adding or multiplying.
static int list_fits(int64_t left, int64_t right, size_t width) {
    return left >= 0 && right >= 0 && left <= INT64_MAX-right &&
           (uint64_t)(left+right) <= PTRDIFF_MAX/width;
}

// A failed hint leaves ordinary per-item growth and its error order intact.
// Keep geometric growth when it already covers the loop. Bound speculation
// in case a later item traps or exits before the count is reached.
static List list_reserve(List a, int64_t count, size_t width, int type) {
    if (!list_fits(a.length,count,width) || count <= 1 || count <= a.length ||
        (uint64_t)(a.length+count) > (64u*1024*1024)/width) return a;
    size_t capacity = (size_t)(a.length+count);
    Storage *s = a.store;
    if (s && (s->refs != 1 || s->used != (size_t)a.length || s->head ||
              capacity <= s->capacity)) return a;
    unsigned char *items = realloc(s ? s->items : NULL,list_slots(capacity,width)*width);
    if (!items) return a;
    if (!s) {
        s = takeSmall(sizeof *s);
        if (!s) s = malloc(sizeof *s);
        if (!s) { free(items); return a; }
        *s = (Storage){1,0,0,width,type,0,0,NULL};
        a.store = s;
    }
    s->items = items;
    s->capacity = capacity;
#ifdef ARNIE_LIST_STATS
    ++list_capacity_changes;
#endif
    return a;
}

static List list_concat(List a, List b, size_t width, int type) {
    int64_t n = a.length+b.length;
    List result = list_copy(a,0,a.length,n,width,type);
    if (b.length) {
        unsigned char *tail = result.store->items+a.length*width;
        memcpy(tail,b.store->items,b.length*width);
#ifdef ARNIE_LIST_STATS
        list_copied_bytes += b.length*width;
#endif
        if (LIST_MANAGED(type))
            for (int64_t i=0; i<b.length; ++i) element_arc(type,tail+i*width,1);
        result.length = result.store->used = n;
    }
    return result;
}

static List list_fill(int64_t n, void *item, size_t width, int type) {
    if (!n) return (List){0};
    List result = list_copy((List){0},0,0,n,width,type);
    int managed = LIST_MANAGED(type);
    for (int64_t i=0; i<n; ++i) {
        memcpy(result.store->items+i*width,item,width);
        if (managed) element_arc(type,item,1);
    }
    result.length = result.store->used = n;
    return result;
}
