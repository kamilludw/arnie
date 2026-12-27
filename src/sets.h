// Sets use map storage. Each table has one element type, so native integer
// bytes and the original string or bytes buffer suffice as private keys.
static Map set_add(Map a, String *key, void *item, size_t width, int type) {
    if (!map_find(a,(MapKey){.text=key})) return map_put(a,key,item,width,type);
    arcMap(a,1);
    return a;
}

static int equalSet(Map a, Map b) {
    if (a.length != b.length) return 0;
    for (int64_t i=0; i<a.length; ++i)
        if (!map_find(b,a.store->keys[i])) return 0;
    return 1;
}

static Map set_union(Map a, Map b) {
    arcMap(a,1);
    for (int64_t i=0; i<b.length; ++i) {
        Table *s = b.store;
        Map next = set_add(a,s->keys[i].text,s->items+i*s->width,s->width,s->type);
        arcMap(a,0);
        a = next;
    }
    return a;
}

static Map set_filter(Map a, Map b, int present) {
    Map out = {0};
    for (int64_t i=0; i<a.length; ++i) {
        Table *s = a.store;
        String *key = s->keys[i].text;
        if ((map_find(b,(MapKey){.text=key}) != 0) == present) {
            Map next = map_put(out,key,s->items+i*s->width,s->width,s->type);
            arcMap(out,0);
            out = next;
        }
    }
    return out;
}
