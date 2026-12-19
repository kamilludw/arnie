// IR: maps
typedef struct {
    size_t refs, used, capacity, width;
    int type;
    String **keys;
    unsigned char *items;
    uint32_t *slots;
} Table;
typedef struct { Table *store; int64_t length; } Map;

static void arcMap(Map m, int retain) {
    Table *s = m.store;
    if (!s) return;
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
        while (s->used) {
            size_t i = --s->used;
            element_arc(s->type,s->items+i*s->width,0);
            arc(s->keys[i],0);
        }
        free(s->keys); free(s->items); free(s->slots); free(s);
    }
}

// Zero reads a one-based index.
static size_t map_slot(Table *s,size_t b,size_t i) {
    if (s->capacity<=UINT32_MAX)
        return i ? (s->slots[b]=(uint32_t)i) : s->slots[b];
    size_t *p = (void *)s->slots;
    return i ? (p[b]=i) : p[b];
}

static size_t map_bucket(Table *s, String *key) {
    uint32_t hash = 2166136261u;
    for (size_t i=0; i<key->length; ++i) hash = (hash ^ (unsigned char)key->bytes[i])*16777619u;
    hash ^= hash >> 16;
    size_t mask=2*s->capacity-1, b=hash & mask, pos;
    while ((pos = map_slot(s,b,0)) && !same(s->keys[pos-1],key)) b = (b+1) & mask;
    map_probe(((b-hash) & mask)+1);
    return b;
}

static size_t map_find(Map m, String *key, size_t *bucket) {
    if (!m.store) return 0;
    size_t b = map_bucket(m.store,key);
    if (bucket) *bucket = b;
    size_t pos = map_slot(m.store,b,0);
    return pos <= (size_t)m.length ? pos : 0;
}

static int map_get(Map m, String *key, void *out) {
    size_t pos = map_find(m,key,NULL);
    if (pos) memcpy(out,m.store->items+(pos-1)*m.store->width,m.store->width);
    return pos != 0;
}

static Map map_copy(Map m, size_t skip, size_t capacity, size_t width, int type) {
    if (capacity > SIZE_MAX/width || capacity > SIZE_MAX/sizeof(String *) ||
        capacity > SIZE_MAX/sizeof(size_t)/2) abort();
    if (!m.store || capacity > m.store->capacity) map_growth();
    Table *s = arnie_request(malloc(sizeof *s),sizeof *s);
    if (!s) abort();
    size_t count = (size_t)m.length - (skip != 0);
    size_t k = capacity*sizeof *s->keys, v = capacity*width;
    size_t n = 2*capacity*(capacity>UINT32_MAX ? sizeof(size_t) : sizeof *s->slots);
    *s = (Table){1,count,capacity,width,type,arnie_request(malloc(k),k),
        arnie_request(malloc(v),v),arnie_request(calloc(1,n),n)};
    if (!s->keys || !s->items || !s->slots) abort();
    size_t prefix = skip ? skip-1 : count;
    if (prefix) memcpy(s->items,m.store->items,prefix*width);
    if (prefix < count)
        memcpy(s->items+prefix*width,m.store->items+skip*width,(count-prefix)*width);
    for (size_t i=0; i<s->used; ++i) {
        String *key = s->keys[i] = m.store->keys[i+(i>=prefix)];
        arc(key,1);
        element_arc(type,s->items+i*width,1);
        map_slot(s,map_bucket(s,key),i+1);
    }
    return (Map){s,(int64_t)count};
}

static Map map_delete(Map m, String *key) {
    size_t pos = map_find(m,key,NULL);
    if (!pos) { arcMap(m,1); return m; }
    if (m.length == 1) return (Map){0};
    Table *s = m.store;
    return map_copy(m,pos,s->capacity,s->width,s->type);
}

static Map map_put(Map m, String *key, void *item, size_t width, int type) {
    size_t bucket=0, pos=map_find(m,key,&bucket);
    if (!pos && m.length == INT64_MAX) abort();
    Table *s = m.store;
    if (!pos && s && s->refs == 1 && s->used == (size_t)m.length && s->used < s->capacity) {
        arcMap(m,1);
    } else {
        size_t cap = 4;
        while (cap < (size_t)m.length + !pos) {
            if (cap > SIZE_MAX/2) abort();
            cap *= 2;
        }
        m = map_copy(m,0,cap,width,type);
        s = m.store;
        if (!pos) bucket = map_bucket(s,key);
    }
    if (pos) {
        element_arc(type,s->items+(pos-1)*width,0);
    } else {
        arc(key,1);
        s->keys[s->used] = key;
        pos = ++s->used;
        map_slot(s,bucket,pos);
        ++m.length;
    }
    memcpy(s->items+(pos-1)*width,item,width);
    element_arc(type,item,1);
    return m;
}
