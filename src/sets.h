// The source determines the key kind even when the destination is empty.
static Map set_add_hashed(Map a, MapKey k, void *item, size_t width, int type, int integers, size_t hash) {
    if (!map_search(a,k,hash)) return map_update_hashed(a,k,item,width,type,integers,0,hash);
    arcMap(a,1);
    return a;
}

static Map set_add(Map a, String *key, void *item, size_t width, int type) {
    MapKey k = {.text=key};
    return set_add_hashed(a,k,item,width,type,0,map_hash(k,0));
}

static Map set_add_number(Map a, int64_t item, int type) {
    MapKey k = {.number=item};
    return set_add_hashed(a,k,&item,sizeof item,type,1,map_hash(k,1));
}

static Map set_union(Map a, Map b) {
    arcMap(a,1);
    for (int64_t i=0; i<b.length; ++i) {
        Table *s = b.store;
        Map next = set_add_hashed(a,s->keys[i],s->items+i*s->width,s->width,s->type,s->integers,map_stored(s,i));
        arcMap(a,0);
        a = next;
    }
    return a;
}

static Map set_filter(Map a, Map b, int present) {
    Map out = {0};
    for (int64_t i=0; i<a.length; ++i) {
        Table *s = a.store;
        MapKey key = s->keys[i];
        size_t hash = map_stored(s,i);
        if ((map_search(b,key,hash) != 0) == present) {
            Map next = map_update_hashed(out,key,s->items+i*s->width,s->width,s->type,s->integers,0,hash);
            arcMap(out,0);
            out = next;
        }
    }
    return out;
}
