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

static int order_before(OrderEntry a, OrderEntry b, int text) {
    return text ? string_order(a.text,b.text) <= 0 : a.key <= b.key;
}

static void order_merge(OrderEntry *a, OrderEntry *scratch, size_t n, int text) {
    if (n < 2) return;
    size_t mid = n/2;
    order_merge(a,scratch,mid,text);
    order_merge(a+mid,scratch,n-mid,text);

    // Leave the ordered prefix in place. The first right key wins the next slot.
    size_t i = 0;
    while (i < mid && order_before(a[i],a[mid],text)) i++;
    if (i == mid) return;
    size_t count = mid-i;
    memcpy(scratch,a+i,count * sizeof *a);
    a[i++] = a[mid];
    // While left entries remain, the write cursor precedes the unread right side.
    size_t l = 0, r = mid+1;
    while (l < count) {
        int left = r == n || order_before(scratch[l],a[r],text);
        a[i++] = left ? scratch[l++] : a[r++];
    }
}

// Return true when the original list already has the stable result order.
static int order_sort(OrderEntry *a, size_t n, int text) {
    if (n < 2) return 1;
    int ascending = order_before(a[0],a[1],text);
    for (size_t i=2; i<n; i++) {
        if (order_before(a[i-1],a[i],text) != ascending) {
            OrderEntry *scratch = order_entries(n/2);
            order_merge(a,scratch,n,text);
            free(scratch);
            return 0;
        }
    }
    if (ascending) return 1;
    // Only a strictly decreasing run can be reversed without disturbing ties.
    for (size_t i=0; i<n/2; i++) {
        OrderEntry entry = a[i];
        a[i] = a[n-1-i];
        a[n-1-i] = entry;
    }
    return 0;
}
