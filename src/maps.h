// IR: maps
// Insertion order is independent of the linear-probing index.
// Zero denotes a free bucket. Other entries are one-based physical positions.
typedef union { String *text; int64_t number; } MapKey;
typedef struct {
    RefCount refs;
    size_t used, capacity, width;
    int type;
    unsigned short integers, sparse;
    MapKey *keys;
    unsigned char *items;
    size_t *slots;
} Table;
typedef struct { Table *store; int64_t length; } Map;

// Only a private, fully visible table may acquire holes. Every surviving
// prefix therefore includes all holes, even after an append is discarded.
// Leave dense tables unchanged. Sparse indexes end in a count and byte flags.
static size_t *map_gaps(Table *s) {
    return s->slots + s->capacity * (!s->integers && s->capacity > 4 ? 3 : 2);
}

static unsigned char *map_flags(Table *s) {
    return (unsigned char *)(map_gaps(s)+1);
}

static size_t map_limit(Map m) {
    return (size_t)m.length + (m.store->sparse ? *map_gaps(m.store) : 0);
}

static size_t map_row(Table *s, size_t *cursor) {
    if (s->sparse) while (map_flags(s)[*cursor]) ++*cursor;
    return (*cursor)++;
}

static void arcMap(Map m, int retain) {
    Table *s = m.store;
    if (!s) return;
    if (retain) {
        if (s->refs++ == SIZE_MAX) abort();
    } else if (!--s->refs) {
        while (s->used) {
            size_t i = --s->used;
            if (s->sparse && map_flags(s)[i]) continue;
            element_arc(s->type,s->items+i*s->width,0);
            if (!s->integers) arc(s->keys[i].text,0);
        }
        // Four is the initial capacity. Growth doubles it and shrinking
        // builds a new table, so this block has never been resized.
        if (s->capacity == 4) dropSmall(s->keys,4*sizeof(MapKey));
        else free(s->keys);
        free(s->items);
        free(s->slots);
        free(s);
    }
}

// Spread high bits across the low bits used by the power-of-two index.
static uint64_t map_mix(uint64_t x) {
    x = (x ^ (x >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)) * UINT64_C(0x94d049bb133111eb);
    return x ^ (x >> 31);
}

static size_t map_hash(MapKey key, int integers) {
    size_t hash = 5381;
    if (integers) {
        hash = map_mix((uint64_t)key.number);
    } else {
        for (size_t i=0; i<key.text->length; ++i)
            hash = hash*33 + (unsigned char)key.text->bytes[i];
        // Consecutive decimal suffixes otherwise land in adjacent buckets.
        if (key.text->length && key.text->bytes[0] >= '0' && key.text->bytes[0] <= '9')
            hash = map_mix(hash);
    }
    return hash;
}

static size_t map_bucket(Table *s, MapKey key, size_t hash) {
    size_t mask = 2*s->capacity-1;
    size_t b = hash & mask;
    while (s->slots[b]) {
        MapKey stored = s->keys[s->slots[b]-1];
        if (s->integers ? stored.number == key.number : same(stored.text,key.text)) break;
        b = (b+1) & mask;
    }
    map_probe(((b-hash) & mask)+1);
    return b;
}

static size_t map_search(Map m, MapKey key, size_t hash) {
    if (!m.length) return 0;
    size_t pos = m.store->slots[map_bucket(m.store,key,hash)];
    return pos <= map_limit(m) ? pos : 0;
}

static size_t map_find(Map m, MapKey key) {
    return m.length ? map_search(m,key,map_hash(key,m.store->integers)) : 0;
}

static int map_get(Map m, MapKey key, void *out) {
    size_t pos = map_find(m,key);
    if (pos) memcpy(out,m.store->items+(pos-1)*m.store->width,m.store->width);
    return pos != 0;
}

// IR: maps
// Above four entries, keep text hashes in dense order after the buckets.
// The first growth seeds the cache. Integer mixing costs constant time.
static size_t map_words(size_t capacity, size_t width, int integers) {
    size_t words = !integers && capacity > 4 ? 3 : 2;
    if (capacity > SIZE_MAX/width || capacity > SIZE_MAX/sizeof(MapKey) ||
        capacity > SIZE_MAX/sizeof(size_t)/words) abort();
    return capacity*words;
}

static size_t map_stored(Table *s, size_t i) {
    if (!s->integers && s->capacity > 4) return s->slots[2*s->capacity+i];
    return map_hash(s->keys[i],s->integers);
}

static void map_index(Table *s, size_t i, size_t hash) {
    if (!s->integers && s->capacity > 4) s->slots[2*s->capacity+i] = hash;
    s->slots[map_bucket(s,s->keys[i],hash)] = i+1;
}

static Map map_copy(Map m, size_t skip, size_t capacity, size_t width, int type, int integers) {
    size_t words = map_words(capacity,width,integers);
    if (!m.store || capacity > m.store->capacity) map_growth();
    Table *s = malloc(sizeof *s);
    if (!s) abort();
    size_t count = (size_t)m.length - (skip != 0);
    MapKey *keys = capacity == 4 ? takeSmall(4*sizeof(MapKey)) : NULL;
    if (!keys) keys = malloc(capacity*sizeof(MapKey));
    *s = (Table){1,count,capacity,width,type,integers,0,keys,
                 malloc(capacity*width),calloc(words,sizeof(size_t))};
    if (!s->keys || !s->items || !s->slots) abort();
    size_t prefix = skip ? skip-1 : count;
    size_t cursor = 0;
    if (count && !m.store->sparse) {
        if (prefix) memcpy(s->items,m.store->items,prefix*width);
        if (prefix < count)
            memcpy(s->items+prefix*width,m.store->items+skip*width,(count-prefix)*width);
    }
    for (size_t i=0; i<s->used; ++i) {
        size_t old = i+(i>=prefix);
        if (m.store->sparse) {
            old = map_row(m.store,&cursor);
            if (old+1 == skip) old = map_row(m.store,&cursor);
            memcpy(s->items+i*width,m.store->items+old*width,width);
        }
        MapKey key = s->keys[i] = m.store->keys[old];
        if (!integers) arc(key.text,1);
        element_arc(type,s->items+i*width,1);
        map_index(s,i,map_stored(m.store,old));
    }
    return (Map){s,(int64_t)count};
}

// IR: maps
// Shift only entries whose probe path crosses the vacated bucket. Distances
// wrap modulo the bucket count. Surviving keys and values stay in place.
static void map_erase(Table *s, size_t hole) {
    size_t mask = 2*s->capacity-1;
    size_t i = s->slots[hole]-1;
    for (size_t b=(hole+1)&mask; s->slots[b]; b=(b+1)&mask) {
        size_t hash = map_stored(s,s->slots[b]-1);
        if (((hole-hash)&mask) < ((b-hash)&mask)) {
            s->slots[hole] = s->slots[b];
            hole = b;
        }
    }
    s->slots[hole] = 0;
    if (!s->sparse) {
        size_t words = map_words(s->capacity,s->width,s->integers);
        if (words >= (SIZE_MAX-s->capacity)/sizeof(size_t)) abort();
        s->slots = realloc(s->slots,(words+1)*sizeof(size_t)+s->capacity);
        if (!s->slots) abort();
        *map_gaps(s) = 0;
        memset(map_flags(s),0,s->capacity);
        s->sparse = 1;
    }
    ++*map_gaps(s);
    map_flags(s)[i] = 1;
    element_arc(s->type,s->items+i*s->width,0);
    if (!s->integers) arc(s->keys[i].text,0);
}

static Map map_remove(Map m, MapKey key, int reuse) {
    Table *s = m.store;
    if (!m.length) return (Map){0};
    size_t bucket = map_bucket(s,key,map_hash(key,s->integers));
    size_t pos = s->slots[bucket];
    if (!pos || pos > map_limit(m)) {
        arcMap(m,1);
        return m;
    }
    if (m.length == 1) return (Map){0};
    size_t capacity = s->capacity;
    if (capacity > 4 && (size_t)m.length-1 <= capacity/4) capacity /= 2;
    else if (reuse && s->refs == 1 && s->used == map_limit(m)) {
        map_erase(s,bucket);
        --m.length;
        arcMap(m,1);
        return m;
    }
    return map_copy(m,pos,capacity,s->width,s->type,s->integers);
}

static Map map_delete(Map m, MapKey key) {
    return map_remove(m,key,0);
}

// IR: maps
// Unique full tables keep ownership of the dense arrays. An incoming
// item can point into the old value array, so preserve its byte offset.
static void *map_grow(Table *s, void *item) {
    if (s->capacity > SIZE_MAX/2) abort();
    size_t capacity = 2*s->capacity;
    size_t words = map_words(capacity,s->width,s->integers);
    uintptr_t offset = (uintptr_t)item - (uintptr_t)s->items;
    s->keys = realloc(s->keys,capacity*sizeof(MapKey));
    s->items = realloc(s->items,capacity*s->width);
    if (!s->keys || !s->items) abort();
    if (offset < s->used*s->width) item = s->items+offset;
    Table old = *s;
    s->slots = calloc(words,sizeof(size_t));
    if (!s->slots) abort();
    s->capacity = capacity;
    for (size_t i=0; i<s->used; ++i) map_index(s,i,map_stored(&old,i));
    free(old.slots);
    map_growth();
    return item;
}

static Map map_update_hashed(Map m, MapKey key, void *item, size_t width, int type,
                             int integers, int replace, size_t hash) {
    size_t pos = map_search(m,key,hash);
    if (!pos && m.length == INT64_MAX) abort();
    Table *s = m.store;
    // Replacement needs a dead input. Appending preserves its visible prefix.
    int compact = !pos && s && s->sparse && s->used == s->capacity;
    if (s && s->refs == 1 && s->used == map_limit(m) &&
        !compact && (!pos || replace)) {
        if (!pos && s->used == s->capacity) item = map_grow(s,item);
        arcMap(m,1);
    } else {
        size_t capacity = 4;
        // Leave spare space after compaction, even under alternating
        // deletion and insertion at nearly full capacity.
        size_t need = (size_t)m.length + !pos;
        if (compact) need += (size_t)m.length/2;
        while (capacity < need) {
            if (capacity > SIZE_MAX/2) abort();
            capacity *= 2;
        }
        m = map_copy(m,0,capacity,width,type,integers);
        if (pos && s->sparse) pos = map_search(m,key,hash);
        s = m.store;
    }
    // A replacement can borrow the old value. Retain before dropping it.
    element_arc(type,item,1);
    if (pos) {
        element_arc(type,s->items+(pos-1)*width,0);
    } else {
        if (!integers) arc(key.text,1);
        s->keys[s->used] = key;
        map_index(s,s->used,hash);
        pos = ++s->used;
        ++m.length;
    }
    memcpy(s->items+(pos-1)*width,item,width);
    return m;
}

static Map map_update(Map m, MapKey key, void *item, size_t width, int type, int integers, int replace) {
    return map_update_hashed(m,key,item,width,type,integers,replace,map_hash(key,integers));
}

static Map map_put(Map m, String *key, void *item, size_t width, int type) {
    return map_update(m,(MapKey){.text=key},item,width,type,0,0);
}
