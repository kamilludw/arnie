// [capacity, next ticket, id, priority, ticket, ...] in binary heap order.
#ifdef ARNIE_PRIORITY_STATS
static _Thread_local size_t priority_comparisons;
#endif

static List priority_new(int64_t limit) {
    if (limit < 1 || limit > 65536) return (List){0};
    List q = list_copy((List){0},0,0,2,sizeof(int64_t),0);
    int64_t *a = (int64_t *)q.store->items;
    a[0] = limit;
    a[1] = 0;
    q.store->used = q.length = 2;
    return q;
}

static int64_t priority_length(List q) {
    if (q.length < 2 || (q.length-2)%3) return -1;
    int64_t *a = (int64_t *)q.store->items;
    int64_t n = (q.length-2)/3;
    if (a[0] < 1 || a[0] > 65536 || n > a[0] || a[1] < n) return -1;
    return n;
}

static OptInt priority_peek(List q) {
    if (priority_length(q) <= 0) return (OptInt){0};
    return (OptInt){1,((int64_t *)q.store->items)[2]};
}

static int priority_less(int64_t *a, int64_t *b) {
#ifdef ARNIE_PRIORITY_STATS
    ++priority_comparisons;
#endif
    return a[1] == b[1] ? a[2] < b[2] : a[1] < b[1];
}

static List priority_update(List q, int push, int64_t id, int64_t key, int replace) {
    int64_t n = priority_length(q);
    if (n < 0) return (List){0};
    int64_t *a = (int64_t *)q.store->items;
    if (push ? n == a[0] || a[1] == INT64_MAX : !n) {
        arcList(q,1);
        return q;
    }

    // Only an assignment replacing its sole input owner may overwrite slots.
    size_t size = q.length + (push ? 3 : -3);
    if (replace && q.store->refs == 1 && q.store->capacity >= size) arcList(q,1);
    else {
        size_t capacity = q.length;
        if (push) {
            capacity = 2*capacity+3;
            if (capacity > (size_t)a[0]*3+2) capacity = a[0]*3+2;
        }
        q = list_copy(q,0,q.length,capacity,sizeof(int64_t),0);
        a = (int64_t *)q.store->items;
    }
    q.store->used = q.length = size;
    int64_t *heap = a+2, item[3];
    size_t width = sizeof item;
    int64_t i;
    if (push) {
        item[0] = id;
        item[1] = key;
        item[2] = a[1]++;
        i = n;
        while (i) {
            int64_t parent = (i-1)/2;
            if (!priority_less(item,heap+3*parent)) break;
            memcpy(heap+3*i,heap+3*parent,width);
            i = parent;
        }
    } else {
        if (!--n) {
            a[1] = 0;
            return q;
        }
        memcpy(item,heap+3*n,width);
        i = 0;
        while (2*i+1 < n) {
            int64_t child = 2*i+1;
            if (child+1 < n && priority_less(heap+3*(child+1),heap+3*child)) child++;
            if (!priority_less(heap+3*child,item)) break;
            memcpy(heap+3*i,heap+3*child,width);
            i = child;
        }
    }
    memcpy(heap+3*i,item,width);
    return q;
}

static List priority_push(List q, int64_t id, int64_t key, int replace) {
    return priority_update(q,1,id,key,replace);
}

static List priority_pop(List q, int replace) {
    return priority_update(q,0,0,0,replace);
}
