// A lookup does not consume expression input or mark an import used.
static int nominal_index(int owner, const char *key) {
    if (io_error && owner == module && !strcmp(key,"IoError")) return io_error-RECORD;
    for (int i=resolve(&record_names,records,sizeof *records,key,NULL); i>=0; i=record_names.links[i]-1)
        if (!strcmp(records[i].name,key) && inputs[origin(records[i].decl.line)].module == owner) return i;
    return -1;
}

static int record_index(void) {
    char key[64];
    name(key);
    if (imported(module,key)) fail(9,"type shadows import");
    return nominal_index(module,key);
}

static const char *peek_name(const char *p, char key[64]) {
    const char *start = p;
    while (word(*p)) p++;
    size_t n = (size_t)(p-start);
    if (!n || n > 63) return NULL;
    memcpy(key,start,n);
    key[n] = 0;
    return p + strspn(p," ");
}

static bool nominal_ahead(void) {
    char key[64];
    const char *p = peek_name(cur,key);
    if (!p) return false;
    Import *edge = imported(module,key);
    if (!edge) return nominal_index(module,key) >= 0;
    if (*p++ != '.' || !peek_name(p+strspn(p," "),key)) return false;
    return nominal_index(edge->target,key) >= 0;
}

static Type record_type(void) {
    if (io_error && take("IoError")) return io_error;
    char key[64];
    name(key);
    Import *edge = imported(module,key);
    if (edge) {
        if (!take(".")) fail(17,"expected qualified type");
        name(key);
        edge->used = true;
    }
    int i = nominal_index(edge ? edge->target : module,key);
    if (i < 0) fail(17,"unknown record type");
    if (edge && !records[i].public) fail(7,"private type");
    return RECORD+i;
}

static void variant_name(Type t, char key[64]) {
    if (t == io_error) {
        for (size_t i=0; i<sizeof io_variants / sizeof *io_variants; i++)
            if (take(io_variants[i])) { strcpy(key,io_variants[i]); return; }
    }
    name(key);
}
