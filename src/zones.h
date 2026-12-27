// Match the complete byte string, including any embedded zero.
static const TimeZone *find_zone(String *name) {
    size_t lo = 0, hi = sizeof time_zones/sizeof *time_zones;
    while (lo < hi) {
        size_t mid = lo + (hi-lo)/2;
        const char *key = time_zones[mid].name;
        size_t n = strlen(key);
        int cmp = memcmp(name->bytes,key,name->length < n ? name->length : n);
        if (!cmp && name->length == n) return &time_zones[mid];
        if (cmp < 0 || (!cmp && name->length < n)) hi = mid;
        else lo = mid+1;
    }
    return NULL;
}

// Test the matched name. Regional zones can share UTC's transition data.
static int utc_zone(const TimeZone *zone) {
    const char *name = zone->name;
    if (!strncmp(name,"Etc/",4)) name += 4;
    return !strcmp(name,"UTC") || !strcmp(name,"UCT") ||
           !strcmp(name,"Universal") || !strcmp(name,"Zulu");
}

static const int64_t zone_limit = 2145916800000LL;

// Last transition at or before ms. Each series starts at the epoch.
static int zone_index(const TimeZone *zone, int64_t ms) {
    int lo = zone->first, hi = lo+zone->count;
    while (hi-lo > 1) {
        int mid = lo + (hi-lo)/2;
        if (zone_changes[mid].start <= ms/1000) lo = mid;
        else hi = mid;
    }
    return lo;
}

static OptInt offset_seconds(int64_t ms, String *name) {
    const TimeZone *zone = find_zone(name);
    if (!zone) return (OptInt){0};
    if (utc_zone(zone)) return (OptInt){1,0};
    if (ms < 0 || ms >= zone_limit) return (OptInt){0};
    return (OptInt){1,zone_changes[zone_index(zone,ms)].offset};
}

static OptInt parse_local(String *s, String *name) {
    const TimeZone *zone = find_zone(name);
    OptInt local = parse_stamp(s,1);
    if (!zone || !local.present) return (OptInt){0};
    if (utc_zone(zone)) return local;
    if (local.value < 0 || local.value >= zone_limit) return (OptInt){0};
    // Every offset is less than a day in magnitude. Intersect the candidate
    // with each UTC interval in reach, rejecting both gaps and overlaps.
    int first = zone_index(zone,local.value > DAY_MS ? local.value-DAY_MS : 0);
    int last = zone_index(zone,local.value+DAY_MS);
    OptInt result = {0};
    for (int i=first; i<=last; ++i) {
        int64_t ms = local.value - zone_changes[i].offset*1000;
        if (ms < 0 || ms >= zone_limit || zone_index(zone,ms) != i) continue;
        if (result.present) return (OptInt){0};
        result = (OptInt){1,ms};
    }
    return result;
}
