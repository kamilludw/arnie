// Embedded in generated C. A zero count denotes immortal static storage.
typedef struct { size_t refs; const char *bytes; } String;
static size_t arc_live, arc_allocations;

static void arc(String *s, int retain) {
    if (!s->refs) return;
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
#ifdef ARC_FREE
        ARC_FREE(s->bytes);
#endif
        --arc_live;
        free(s);
    }
}

static String *concat(String *a, String *b) {
    size_t n = strlen(a->bytes), m = strlen(b->bytes);
    if (n > SIZE_MAX - sizeof(String) - 1 ||
        m > SIZE_MAX - sizeof(String) - 1 - n) abort();
    String *s = malloc(sizeof *s + n + m + 1);
    if (!s) abort();
    char *p = (char *)(s+1);
    memcpy(p,a->bytes,n);
    memcpy(p+n,b->bytes,m+1);
    *s = (String){1,p};
    ++arc_live;
    ++arc_allocations;
    return s;
}
