// Unicode 17.0.0 default extended grapheme clusters, UAX #29 revision 47.
static unsigned gb_properties(uint32_t cp) {
    size_t lo = 0, hi = sizeof gb_ranges / sizeof *gb_ranges;
    while (lo < hi) {
        size_t mid = lo + (hi-lo)/2;
        if (cp < gb_ranges[mid].lo) hi = mid;
        else if (cp > gb_ranges[mid].hi) lo = mid+1;
        else return gb_ranges[mid].flags;
    }
    return GB_Other;
}

typedef struct {
    unsigned prev;
    int odd_ri, pictograph, joined, consonant, linked;
} BreakState;

static int gb_break(BreakState s, unsigned flags) {
    unsigned a = s.prev, b = flags & 15;
    if (a == GB_CR && b == GB_LF) return 0;
    if ((a >= GB_CR && a <= GB_Control) || (b >= GB_CR && b <= GB_Control)) return 1;
    if (a == GB_L && (b == GB_L || b == GB_V || b == GB_LV || b == GB_LVT)) return 0;
    if ((a == GB_LV || a == GB_V) && (b == GB_V || b == GB_T)) return 0;
    if ((a == GB_LVT || a == GB_T) && b == GB_T) return 0;
    if (b == GB_Extend || b == GB_ZWJ || b == GB_SpacingMark || a == GB_Prepend) return 0;
    if (s.linked && (flags & IN_Consonant)) return 0;
    if (s.joined && (flags & GB_EP)) return 0;
    if (s.odd_ri && b == GB_Regional_Indicator) return 0;
    return 1;
}

static List graphemes(String *s, int line, int column, size_t start, size_t end) {
    List result = {0};
    BreakState state = {0};
    size_t lo = 0, i = 0;
    const unsigned char *bytes = (const unsigned char *)s->bytes;
    while (lo < s->length) {
        size_t pos = i;
        unsigned flags = 0;
        if (i < s->length) {
            // String already guarantees complete, well-formed UTF-8.
            uint32_t cp = bytes[i++];
            if (cp >= 128) {
                int n = cp < 224 ? 1 : cp < 240 ? 2 : 3;
                cp &= 63u >> n;
                while (n--) cp = (cp << 6) | (bytes[i++] & 63);
            }
            flags = gb_properties(cp);
        }
        if (pos == s->length || (pos && gb_break(state,flags))) {
            String *part = slice(s,lo,pos,line,line,column,start,end);
            List next = list_append(result,&part,sizeof part,GB_STRING);
            arc(part,0);
            arcList(result,0);
            result = next;
            lo = pos;
        }
        // Track the three unbounded suffixes needed by GB9c, GB11 and GB12/13.
        if (!(flags & (IN_Linker|IN_Extend))) {
            state.consonant = flags & IN_Consonant;
            state.linked = 0;
        } else if (flags & IN_Linker) state.linked = state.consonant;
        state.prev = flags & 15;
        state.joined = state.pictograph && state.prev == GB_ZWJ;
        if (state.prev != GB_Extend) state.pictograph = flags & GB_EP;
        state.odd_ri = state.prev == GB_Regional_Indicator && !state.odd_ri;
    }
    return result;
}
