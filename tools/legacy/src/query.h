typedef struct {
    const char *name, *module;
    size_t budget;
    bool api;
} Query;

static bool query_options(Query *q, int argc, char **argv) {
    if ((argc-3)%2) return false;
    for (int i=3; i<argc; i+=2) {
        const char *s = argv[i+1];
        if (!*s) return false;
        if (!strcmp(argv[i],"--name") && !q->name) q->name = s;
        else if (!strcmp(argv[i],"--module") && !q->module) q->module = s;
        else if (!strcmp(argv[i],"--bytes") && !q->budget) {
            while (*s) {
                unsigned digit = (unsigned)(*s++ - '0');
                if (digit > 9 || q->budget > (SIZE_MAX-digit)/10) return false;
                q->budget = q->budget*10 + digit;
            }
            if (q->budget < 64) return false;
        } else return false;
    }
    if (!q->budget) q->budget = SIZE_MAX;
    return true;
}
