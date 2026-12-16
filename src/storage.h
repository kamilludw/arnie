// Charge live capacity, including indexes and scratch space, to one budget.
// The byte bound also keeps every element count and doubled index in int range.
enum { STORAGE_BYTES = 64 * 1024 * 1024 };
static size_t used_bytes;
static bool profiling;
static uint64_t allocation_calls, requested_bytes;

static void *resize(void *ptr, int old, int n, size_t width) {
    used_bytes -= (size_t)old * width;
    if (!n) { free(ptr); return NULL; }
    if ((size_t)n > (STORAGE_BYTES-used_bytes)/width)
        fail(8,"declaration storage exhausted");
    void *p = realloc(ptr,(size_t)n*width);
    if (!p) fail(8,"declaration storage exhausted");
    if (profiling) {
        allocation_calls++;
        requested_bytes += (size_t)n*width;
    }
    used_bytes += (size_t)n*width;
    if (n > old) memset((char *)p+(size_t)old*width,0,(size_t)(n-old)*width);
    return p;
}

static void *grow(void *ptr, int *capacity, size_t width) {
    int n = *capacity ? *capacity*2 : 4;
    ptr = resize(ptr,*capacity,n,width);
    *capacity = n;
    return ptr;
}

// Indexed elements begin with their name. Links and buckets are one-based
// positions, so moving an array never invalidates its index.
typedef struct { int *heads, *links, capacity; } Index;

static int bucket(const char *s, int capacity) {
    uint32_t h = 2166136261u;
    while (*s) h = (h ^ (unsigned char)*s++) * 16777619u;
    return (int)(h % (unsigned)(2*capacity));
}

static void link_name(Index *idx, const char *name, int i) {
    int b = bucket(name,idx->capacity);
    idx->links[i] = idx->heads[b];
    idx->heads[b] = i+1;
}

static void insert_name(Index *idx, const void *array, size_t stride, int i) {
    const char *base = array;
    if (i == idx->capacity) {
        int old = idx->capacity;
        idx->links = grow(idx->links,&idx->capacity,sizeof(int));
        idx->heads = resize(idx->heads,2*old,2*idx->capacity,sizeof(int));
        memset(idx->heads,0,2*(size_t)old*sizeof(int));
        for (int j=0; j<i; ++j) link_name(idx,base+j*stride,j);
    }
    link_name(idx,base+i*stride,i);
}

static int resolve(Index *idx, const void *array, size_t stride, const char *s, uint64_t *probes) {
    if (!idx->capacity) return -1;
    const char *base = array;
    for (int i=idx->heads[bucket(s,idx->capacity)]; i; i=idx->links[i-1]) {
        if (probes) ++*probes;
        if (!strcmp(s,base+(i-1)*stride)) return i-1;
    }
    return -1;
}

static void release_index(Index *idx) {
    resize(idx->heads,2*idx->capacity,0,sizeof(int));
    resize(idx->links,idx->capacity,0,sizeof(int));
    *idx = (Index){0};
}
