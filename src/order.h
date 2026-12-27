// Decorate once in source order. Merge indices, leaving ARC values in place.
typedef struct {
    union { int64_t key; String *text; };
    int64_t index;
} OrderEntry;

static void order_release(OrderEntry *entries, size_t n) {
    for (size_t i=0; i<n; i++) arc(entries[i].text,0);
}

static OrderEntry *order_entries(uint64_t n) {
    if (!n) return NULL;
    if (n > SIZE_MAX / sizeof(OrderEntry)) abort();
    OrderEntry *entries = malloc(n * sizeof *entries);
    if (!entries) abort();
    return entries;
}

static void order_merge(OrderEntry *a, OrderEntry *scratch, size_t n, int text) {
    if (n < 2) return;
    size_t mid = n/2;
    order_merge(a,scratch,mid,text);
    order_merge(a+mid,scratch,n-mid,text);
    size_t l = 0, r = mid;
    for (size_t i=0; i<n; i++) {
        int left = r == n || (l < mid && (text
            ? string_order(a[l].text,a[r].text) <= 0
            : a[l].key <= a[r].key));
        scratch[i] = left ? a[l++] : a[r++];
    }
    memcpy(a,scratch,n * sizeof *a);
}
