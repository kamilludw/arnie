// A record type is its table index plus RECORD. Fields have scalar types only.
typedef struct { char name[64]; Type type; Span decl; } Field;
typedef struct {
    char name[64], ctype[24];
    Span decl;
    int size, capacity;
    Field *fields;
    Index names;
} Record;
static Record *records;
static int record_capacity;
static Index record_names;
static int record_count;

static const char *type_name(Type t) {
    static const char *names[] = {"int","bool","string","void"};
    return t >= RECORD ? records[t-RECORD].name : names[t];
}

static const char *ctype_name(Type t) {
    if (t >= RECORD) return records[t-RECORD].ctype;
    return t == VOID ? "void" : t == STR ? "const char *" : "int64_t";
}

static bool capital(void) { return *cur >= 'A' && *cur <= 'Z'; }

static int record_index(void) {
    spaces();
    if (!capital()) fail(4,"expected a PascalCase record name");
    char *start = cur;
    while (word(*cur)) {
        if (*cur == '_' || cur-start >= 63) fail(4,"expected a PascalCase name of at most 63 bytes");
        cur++;
    }
    char key[64] = {0};
    memcpy(key,start,(size_t)(cur-start));
    return resolve(&record_names,records,sizeof *records,key,NULL);
}

static Type record_type(void) {
    int i = record_index();
    if (i < 0) fail(17,"unknown record type");
    return RECORD+i;
}

static int field_index(Record *r, const char *s) {
    return resolve(&r->names,r->fields,sizeof *r->fields,s,NULL);
}

static Type scalar_type(void) {
    if (take("int")) return INT;
    if (take("bool")) return BOOL;
    if (take("string")) return STR;
    return VOID;
}

static void collect_records(void) {
    next_line();
    while (level >= 0) {
        if (level || !take("WHAT'S IN THIS")) { next_line(); continue; }
        if (record_count == record_capacity) records = grow(records,&record_capacity,sizeof *records);
        spaces();
        char *start = cur;
        if (take("AFFIRMATIVE") || take("NEGATIVE")) fail(4,"reserved name");
        int previous = record_index();
        if (previous >= 0) diagnostic(9,expression(start),records[previous].decl,"duplicate record");
        Record *r = &records[record_count];
        r->decl = expression(start);
        memcpy(r->name,start,(size_t)(cur-start));
        insert_name(&record_names,records,sizeof *records,record_count);
        snprintf(r->ctype,sizeof r->ctype,"Record%d",record_count++);
        end();
        if (level != 1) fail(2,"expected an indented field");
        emit("typedef struct {\n");
        while (level > 0) {
            if (level != 1) fail(2,"unexpected indentation in record");
            if (r->size == r->capacity) r->fields = grow(r->fields,&r->capacity,sizeof *r->fields);
            Field *f = &r->fields[r->size];
            start = cur;
            name(f->name);
            f->decl = expression(start);
            int prior = field_index(r,f->name);
            if (prior >= 0) diagnostic(9,f->decl,r->fields[prior].decl,"duplicate field");
            if (!take(":")) fail(17,"expected ':' after field name");
            f->type = scalar_type();
            if (f->type == VOID || more()) fail(17,"unsupported field type. Use int, bool or string");
            insert_name(&r->names,r->fields,sizeof *r->fields,r->size);
            emit("%s f%d;\n",ctype_name(f->type),r->size++);
            next_line();
        }
        emit("} %s;\n",r->ctype);
    }
    if (fseek(source,0,SEEK_SET)) { perror(path); exit(2); }
    row = 0;
    next_start = 0;
}

static void skip_record(void) {
    do next_line(); while (level > 0);
}

static Value construct(void) {
    Type t = record_type();
    Record *r = &records[t-RECORD];
    if (!take("(")) fail(5,"expected '(' after record name");
    int *args = resize(NULL,0,r->size,sizeof(int));
    if (!take(")")) {
        do {
            char s[64];
            spaces();
            if (!islower((unsigned char)*cur)) fail(24,"record requires named fields");
            name(s);
            if (!take("=") || *cur == '=') fail(24,"record requires named fields");
            int i = field_index(r,s);
            if (i < 0) fail(24,"unknown field");
            if (args[i]) fail(24,"duplicate field");
            Value v = expr(1);
            if (v.type != r->fields[i].type) mismatch(10,v,r->fields[i].type,r->fields[i].decl,"field type mismatch");
            args[i] = v.id;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after fields");
    }
    Value out = {.type=t,.id=++temp};
    emit("%s v%d = {",r->ctype,out.id);
    for (int i=0; i<r->size; i++) {
        if (!args[i]) fail(24,"missing field");
        emit("%sv%d",i ? "," : "",args[i]);
    }
    emit("};\n");
    resize(args,r->size,0,sizeof(int));
    return out;
}

static Value read_field(Value v) {
    if (v.type < RECORD) fail(10,"field access requires a record");
    Record *r = &records[v.type-RECORD];
    char s[64];
    name(s);
    if (take("(")) fail(24,"record methods are unsupported");
    int i = field_index(r,s);
    if (i < 0) fail(24,"unknown field");
    Value out = {.type=r->fields[i].type,.id=++temp};
    emit("%s v%d = v%d.f%d;\n",ctype_name(out.type),out.id,v.id,i);
    return out;
}
