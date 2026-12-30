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
