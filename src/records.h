// Static String headers with zero references use the runtime's immortal
// representation. Fixed-width octal escapes preserve every byte including NUL.
static void emit_assets(void) {
    if (!output || (!asset_count && !has_asset_call)) return;
    emit("static OptBytes embedded_asset(String *key){\n");
    for (int i=0; i<asset_count; i++) {
        Asset a = assets[i];
        emit("if(key->length==%zu && !memcmp(key->bytes,\"%s\",%zu)){\n",
             strlen(a.path),a.path,strlen(a.path));
        emit("static String value={.length=%d,.bytes=\"\"",a.size);
        for (int j=0; j<a.size; j+=64) {
            char buf[257];
            int n = a.size-j < 64 ? a.size-j : 64;
            for (int k=0; k<n; k++) sprintf(buf+4*k,"\\%03o",(unsigned)a.data[j+k]);
            emit("\n\"%s\"",buf);
        }
        emit("};return (OptBytes){1,&value};}\n");
    }
    emit("return (OptBytes){0};}\n");
}

// Records and enums share a nominal type index. Each member is either
// a typed field or a variant with zero or more positional scalar types.
typedef struct { char name[64]; Type type; Span decl; Type *payload; int arity; } Field;
typedef struct { size_t size, align, tag, payload, offset; } Layout;
typedef struct {
    char name[64], ctype[24], optional[65], wrapper[32];
    Layout layout;
    Span decl;
    int size, capacity;
    bool public, interface, enumeration, managed, active, emitted, codec, has_collection, comparable;
    int next_field, equality_owner, list_equality_owner;
    Field *fields;
    Index names;
} Record;
static Record *records;
static int record_capacity;
static Index record_names;
static int record_count;
static Type io_error;
static bool has_archives, has_timed_capture;
static bool has_pattern, has_glob;
static bool has_fixtures, has_multipart, has_walk, has_temporary, has_scope, has_tcp, has_http, has_server, has_header_values, has_https, has_request, has_sql, has_pool;
static bool has_native, has_fragments;
static bool has_png, has_quoted, has_compression, has_json_stream, has_xml, has_csv, has_streams, has_filesystem, has_directory, has_capture, has_options, has_logging;
static const char *io_variants[] = {"Argument","Encoding","Path","Open","Read","Write","Timeout"};

static bool timeout_enabled(void) {
    return has_tcp || has_pool || has_timed_capture;
}

static void add_io_error(void) {
    has_optional = true;
    io_error = RECORD + record_count;
    if (record_count == record_capacity) records = grow(records,&record_capacity,sizeof *records);
    Record *r = &records[record_count];
    *r = (Record){.name="IoError",.ctype="IoError",.wrapper="OptIoError",
                  .optional="IoError?",.enumeration=true};
    for (size_t i=0; i<sizeof io_variants/sizeof *io_variants; i++) {
        if (r->size == r->capacity) r->fields = grow(r->fields,&r->capacity,sizeof *r->fields);
        if (!timeout_enabled() && !strcmp(io_variants[i],"Timeout")) continue;
        strcpy(r->fields[r->size].name,io_variants[i]);
        insert_name(&r->names,r->fields,sizeof *r->fields,r->size++);
    }
    insert_name(&record_names,records,sizeof *records,record_count++);
}

static const char *callback_name(Type t);
static const char *type_name(Type t) {
    if (t >= CALLBACK) return "callback";
    if (t >= LIST) {
        static char names[2][76];
        static int slot;
        char *name = names[slot ^= 1];
        if (t >= SET) snprintf(name,76,"{%s}",type_name(t-SET));
        else if (t >= MAP_LIST) {
            Type map = t >= MAP ? t : list_element(t);
            snprintf(name,76,t >= MAP ? "{%s: %s}" : "[{%s: %s}]",
                     type_name(map_key(map)),type_name(map_value(map)));
        }
        else snprintf(name,76,"[%s]",type_name(t-LIST));
        return name;
    }
    static const char *names[] = {"int","bool","string","bytes","float","void"};
    static const char *options[] = {"int?","bool?","string?","bytes?","float?","NO CHANCE"};
    if (t < 0) return wrapped(t) >= RECORD ? records[wrapped(t)-RECORD].optional : options[wrapped(t)];
    return t >= RECORD ? records[t-RECORD].name : names[t];
}

static const char *ctype_name(Type t) {
    if (t >= CALLBACK) return callback_name(t);
    if (t >= MAP) return "Map";
    if (t >= LIST) return "List";
    static const char *options[] = {"OptInt","OptBool","OptString","OptBytes","OptFloat"};
    if (t < 0) return wrapped(t) >= RECORD ? records[wrapped(t)-RECORD].wrapper : options[wrapped(t)];
    if (t >= RECORD) return records[t-RECORD].ctype;
    if (t == FLOAT) return "double";
    return t == VOID ? "void" : buffer_type(t) ? "String *" : "int64_t";
}

static bool capital(void) { return *cur >= 'A' && *cur <= 'Z'; }

static void nominal_name(char key[64], bool host) {
    identifier(key,true,host);
}

static int type_index(int owner, const char *key) {
    if (io_error && !strcmp(key,"IoError")) return io_error-RECORD;
    for (int i=resolve(&record_names,records,sizeof *records,key,NULL); i>=0; i=record_names.links[i]-1)
        if (!strcmp(records[i].name,key) && inputs[origin(records[i].decl.line)].module == owner) return i;
    return -1;
}

static int record_index(void) {
    char key[64];
    nominal_name(key,io_error && !strncmp(cur,"IoError",7) && !word(cur[7]));
    return type_index(module,key);
}

// Peek through an import only when the selected symbol is a type.
static bool declared_type(void) {
    const char *p = cur;
    int owner = module;
    for (int part=0; part<2; part++) {
        const char *start = p;
        while (word(*p)) p++;
        if (p == start || p-start > 63) return false;
        char key[64] = {0};
        memcpy(key,start,(size_t)(p-start));
        if (type_index(owner,key) >= 0) return true;
        if (!strict_names && isupper(key[0]) && !screaming(key) && !strchr(key,'_')) return true;
        p += strspn(p," ");
        if (*p != '.') return false;
        Import *edge = imported(owner,key);
        if (!edge) return false;
        owner = edge->target;
        p++;
        p += strspn(p," ");
    }
    return false;
}

static bool qualified_type(void) {
    if (!isalpha((unsigned char)*cur)) return false;
    const char *p = cur;
    while (word(*p)) p++;
    p += strspn(p," ");
    if (*p++ != '.') return false;
    p += strspn(p," ");
    size_t n = strcspn(cur," .");
    if (n > 63) return false;
    char key[64] = {0};
    memcpy(key,cur,n);
    return imported(module,key) != NULL && isupper((unsigned char)*p);
}

static Type record_type(void) {
    spaces();
    int owner = module;
    if (qualified_type()) {
        char alias[64];
        name(alias);
        Import *edge = imported(module,alias);
        if (!edge) fail(7,"unknown module");
        edge->used = true;
        module = edge->target;
        take(".");
    }
    spaces();
    char *start = cur;
    int i = record_index();
    if (i >= 0 && owner != module && !records[i].public) fail(7,"private type");
    module = owner;
    if (i < 0) fail(17,"unknown record type");
    binding_site(expression(start),records[i].decl,false);
    return RECORD+i;
}

static int field_index(Record *r, const char *s) {
    return resolve(&r->names,r->fields,sizeof *r->fields,s,NULL);
}

static Type scalar_type(void) {
    if (take("float")) return FLOAT;
    if (take("int")) return INT;
    if (take("bool")) return BOOL;
    if (take("string")) return STR;
    if (take("bytes")) return BYTES;
    return VOID;
}

static void variant(Field *f) {
    if (!take("(")) return;
    int capacity = 0;
    do {
        Type t = scalar_type();
        if (t == VOID) fail(17,"expected scalar payload type (int, float, bool, string or bytes)");
        if (f->arity == capacity) f->payload = grow(f->payload,&capacity,sizeof(Type));
        f->payload[f->arity++] = t;
    } while (take(","));
    if (!take(")")) fail(5,"expected ')' after payload types");
}

// Append a naturally aligned field. A zero width rounds the aggregate size.
static size_t checked_end(size_t offset, size_t align, size_t width, Span at, const char *error) {
    size_t pad = (align - offset % align) % align;
    if (pad > SIZE_MAX-offset || width > SIZE_MAX-offset-pad)
        diagnostic(8,at,none,error);
    return offset + pad + width;
}

static size_t layout_end(size_t offset, size_t align, size_t width, Span at) {
    return checked_end(offset,align,width,at,"enum layout overflow");
}

static void append_layout(Layout *l, Layout member, Span at) {
    l->size = checked_end(l->size,member.align,member.size,at,"record layout overflow");
    if (member.align > l->align) l->align = member.align;
}

static Layout field_layout(Type t, Span at) {
    typedef struct { void *store; int64_t length; } Collection;
    bool optional = t < 0;
    if (optional) t = wrapped(t);
#define MEMBER(T) (Layout){.size=sizeof(T),.align=_Alignof(T)}
    Layout value = t >= LIST ? MEMBER(Collection) :
                   t >= RECORD ? records[t-RECORD].layout :
                   buffer_type(t) ? MEMBER(void *) :
                   t == FLOAT ? MEMBER(double) : MEMBER(int64_t);
    if (!optional) return value;
    Layout wrapper = MEMBER(int);
#undef MEMBER
    append_layout(&wrapper,value,at);
    append_layout(&wrapper,(Layout){.align=wrapper.align},at);
    return wrapper;
}

typedef struct { const char *name; size_t size, align; } Scalar;
#define SCALAR(t) (Scalar){#t,sizeof(t),_Alignof(t)}

static void layout_enum(Record *r) {
    Scalar tag = r->size <= 256 ? SCALAR(uint8_t) :
                 r->size <= 65536 ? SCALAR(uint16_t) : SCALAR(uint32_t);
    emit("%s tag;\n",tag.name);
    size_t payload = 0, align = 1;
    for (int i=0; i<r->size; i++) {
        Field *f = &r->fields[i];
        if (!f->arity) continue;
        if (!payload) emit("union {\n");
        emit("struct {\n");
        size_t end = 0, member_align = 1;
        for (int j=0; j<f->arity; j++) {
            Type t = f->payload[j];
            Scalar field = t == BOOL ? SCALAR(uint8_t) :
                           t == FLOAT ? SCALAR(double) :
                           buffer_type(t) ? SCALAR(const char *) : SCALAR(int64_t);
            end = layout_end(end,field.align,field.size,f->decl);
            if (field.align > member_align) member_align = field.align;
            emit("%s p%d;\n",buffer_type(t) ? "String *" : field.name,j);
        }
        emit("} a%d;\n",i);
        end = layout_end(end,member_align,0,f->decl);
        if (end > payload) payload = end;
        if (member_align > align) align = member_align;
    }
    if (payload) emit("} data;\n");
    payload = layout_end(payload,align,0,r->decl);
    size_t offset = layout_end(tag.size,align,0,r->decl);
    size_t end = layout_end(offset,align,payload,r->decl);
    if (tag.align > align) align = tag.align;
    r->layout = (Layout){layout_end(end,align,0,r->decl),align,tag.size,payload,offset};
}
#undef SCALAR

static void print_layouts(void) {
    for (int i=0; i<record_count; i++) {
        Record *r = &records[i];
        if (!r->enumeration || RECORD+i == io_error) continue;
        Layout l = r->layout;
        printf("%s size=%zu align=%zu tag=%zu payload=%zu offset=%zu\n",
               r->name,l.size,l.align,l.tag,l.payload,l.offset);
    }
}

static void enum_equality(Record *r) {
    emit("static inline int equal%s(%s a, %s b) {\n",r->ctype,r->ctype,r->ctype);
    emit("if (a.tag != b.tag) return 0;\nswitch (a.tag) {\n");
    for (int i=0; i<r->size; i++) {
        Field *f = &r->fields[i];
        if (!f->arity) continue;
        emit("case %d:\n",i);
        for (int j=0; j<f->arity; j++) {
            if (buffer_type(f->payload[j]))
                emit("if (!same(a.data.a%d.p%d,b.data.a%d.p%d)) return 0;\n",i,j,i,j);
            else emit("if (a.data.a%d.p%d != b.data.a%d.p%d) return 0;\n",i,j,i,j);
        }
        emit("return 1;\n");
    }
    emit("default: return 1;\n}\n}\n");
}

// Ownership postorder resolves every child before its parent. In particular,
// a map anywhere inside a list or record rules out equality for the whole type.
static bool comparable(Type t) {
    if (t < 0) t = wrapped(t);
    if (t >= SET) return t < CALLBACK;
    if (t >= MAP_LIST) return false;
    if (t >= LIST) t = list_element(t);
    return t < RECORD ? t != VOID : records[t-RECORD].comparable;
}

// Keep definitions with the module that calls them, including in cache
// entries and parallel workers. A block prototype lets us defer each body
// until the end of the module, without a second source pass.
static Type *comparisons;
static int comparison_count, comparison_capacity;

static void declare_equality(Type t, int owner) {
    if (!output || t < RECORD || (t < LIST && records[t-RECORD].enumeration)) return;
    static int scalar_lists[VOID], sets;
    const char *type = ctype_name(t);
    if (t >= SET) t = SET;
    emit("int equal%s_%d_%d(const %s *,const %s *);\n",type,t,owner,type,type);
    int *seen;
    if (t == SET) seen = &sets;
    else if (t < LIST) seen = &records[t-RECORD].equality_owner;
    else {
        Type item = list_element(t);
        seen = item < VOID ? &scalar_lists[item] : &records[item-RECORD].list_equality_owner;
    }
    if (*seen == owner+1) return;
    *seen = owner+1;
    if (comparison_count == comparison_capacity)
        comparisons = grow(comparisons,&comparison_capacity,sizeof *comparisons);
    comparisons[comparison_count++] = t;
}

static void emit_equal(Type t, int owner, const char *a, const char *b) {
    if (t >= RECORD && t < LIST && records[t-RECORD].enumeration)
        emit("equal%s(%s,%s)",ctype_name(t),a,b);
    else if (t >= RECORD)
        emit("equal%s_%d_%d(&%s,&%s)",ctype_name(t),t >= SET ? SET : t,owner,a,b);
    else if (buffer_type(t)) emit("same(%s,%s)",a,b);
    else emit("%s == %s",a,b);
}

static void record_equality(Record *r, int owner) {
    for (int i=0; i<r->size; ++i) {
        Type field = r->fields[i].type;
        Type t = field < 0 ? wrapped(field) : field;
        declare_equality(t,owner);
        if (field < 0) emit("if(a->f%d.present!=b->f%d.present)return 0;\nif(a->f%d.present)",i,i,i);
        char a[32], b[32];
        snprintf(a,sizeof a,"a->f%d%s",i,field < 0 ? ".value" : "");
        snprintf(b,sizeof b,"b->f%d%s",i,field < 0 ? ".value" : "");
        emit("if(!(");
        emit_equal(t,owner,a,b);
        emit("))return 0;\n");
    }
}

// Processing a list or record can enqueue more helpers. The worklist keeps
// nested declarations off the compiler's call stack.
static void emit_comparisons(int owner) {
    for (int i=0; i<comparison_count; ++i) {
        Type t = comparisons[i];
        const char *type = ctype_name(t);
        emit("int equal%s_%d_%d(const %s *a,const %s *b){\n",type,t,owner,type,type);
        if (t < LIST) record_equality(&records[t-RECORD],owner);
        else {
            emit("if(a->length!=b->length)return 0;\n");
            if (t == SET) emit("size_t cursor=0;\n");
            emit("for(int64_t i=0;i<a->length;++i){\n");
            if (t == SET) emit("if(!map_find(*b,a->store->keys[map_row(a->store,&cursor)]))return 0;\n");
            else {
                Type item = list_element(t);
                const char *element = ctype_name(item);
                declare_equality(item,owner);
                emit("%s *x=(%s *)a->store->items;\n%s *y=(%s *)b->store->items;\n",element,element,element,element);
                emit("if(!(");
                emit_equal(item,owner,"x[i]","y[i]");
                emit("))return 0;\n");
            }
            emit("}\n");
        }
        emit("return 1;}\n");
    }
    comparison_count = 0;
}

static void rewind_records(void) {
    discovering = false;
    row = 0;
    select_input(0);
}

static Type parse_type(bool result);
static bool managed(Type t);

static void optional_type(Type t) {
    emit("typedef struct { int present; %s value; } %s;\n",ctype_name(t),ctype_name(wrapped(t)));
}

static bool json_supported(Type t) {
    if (t < 0) t = wrapped(t);
    if (t >= RECORD) return t < LIST && records[t-RECORD].codec;
    return t != BYTES;
}

// Called in ownership order so nested declarations have already been checked.
static void json_schema(Record *r) {
    for (int i=0; i<r->size; ++i) {
        Field *f = &r->fields[i];
        if (!r->enumeration && !json_supported(f->type)) return;
        for (int j=0; j<f->arity; ++j) if (!json_supported(f->payload[j])) return;
    }
    r->codec = true;
}

static bool toml_supported(Type t) {
    if (t < RECORD || t >= LIST) return false;
    Record *r = &records[t-RECORD];
    if (r->enumeration || !r->codec) return false;
    for (int i=0; i<r->size; ++i) {
        Type f = r->fields[i].type;
        if (f != STR && f != INT && f != BOOL) return false;
    }
    return true;
}

static void emit_schemas(void) {
    static const char *const chunks[] = {
#include "../build/typed_json.inc"
    };
    emit("enum { J_INT=%d,J_BOOL=%d,J_FLOAT=%d,J_BIT=-1 };\n",INT,BOOL,FLOAT);
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    emit("static const JsonSchema *jsonSchema(int type){switch(type){\n");
    for (int n=0; n<record_count; ++n) {
        Record *r = &records[n];
        if (!r->codec) continue;
        emit("case %d:{\n",RECORD+n);
        for (int i=0; i<r->size; ++i) {
            Field *f = &r->fields[i];
            if (r->enumeration && !f->arity) continue;
            emit("static const JsonSlot slots%d[]={",i);
            if (r->enumeration) {
                for (int j=0; j<f->arity; ++j)
                    emit("{%d,offsetof(%s,data.a%d.p%d),0},",f->payload[j]==BOOL ? -1 : f->payload[j],r->ctype,i,j);
            } else {
                Type t = f->type;
                emit("{%d,offsetof(%s,f%d),",t < 0 ? wrapped(t) : t,r->ctype,i);
                if (t < 0) emit("offsetof(%s,value)",ctype_name(t));
                else emit("0");
                emit("}");
            }
            emit("};\n");
        }
        emit("static const JsonMember fields[]={\n");
        for (int i=0; i<r->size; ++i) {
            Field *f = &r->fields[i];
            int count = r->enumeration ? f->arity : 1;
            if (count) emit("{\"%s\",%d,slots%d},\n",f->name,count,i);
            else emit("{\"%s\",0,NULL},\n",f->name);
        }
        emit("};static const JsonSchema schema={%zu,%d,fields};return &schema;}\n",r->layout.tag,r->size);
    }
    emit("default:abort();}}\n");
}

static void emit_record(Record *r) {
    if (has_codec) json_schema(r);
    bool enumeration = r->enumeration;
    emit("typedef struct {\n");
    if (enumeration) layout_enum(r);
    else {
        for (int i=0; i<r->size; i++) {
            Field *f = &r->fields[i];
            append_layout(&r->layout,field_layout(f->type,f->decl),f->decl);
            emit("%s f%d;\n",ctype_name(f->type),i);
        }
        append_layout(&r->layout,(Layout){.align=r->layout.align},r->decl);
    }
    emit("} %s;\n",r->ctype);
    if (enumeration) enum_equality(r);
    r->comparable = true;
    for (int i=0; i<r->size; i++) {
        Field *f = &r->fields[i];
        if (!enumeration && !comparable(f->type)) r->comparable = false;
        if (!enumeration && managed(f->type)) {
            r->managed = true;
            // Even through nested records, collection updates rely on seeing
            // the extra owner when deciding whether storage can be reused.
            Type t = f->type < 0 ? wrapped(f->type) : f->type;
            if (t >= LIST || (t >= RECORD && records[t-RECORD].has_collection))
                r->has_collection = true;
        }
        for (int j=0; j<f->arity; j++)
            if (buffer_type(f->payload[j])) r->managed = true;
    }
    if (r->managed) {
        emit("static void arc%s(%s v,int retain){\n",r->ctype,r->ctype);
        for (int i=r->size-1; i>=0; i--) {
            Field *f = &r->fields[i];
            if (!enumeration && managed(f->type)) {
                Type t = f->type;
                if (t < 0) emit("if(v.f%d.present) ",i);
                Type base = t < 0 ? wrapped(t) : t;
                emit("arc%s(v.f%d%s,retain);\n",buffer_type(base) ? "" : ctype_name(base),
                     i,t < 0 ? ".value" : "");
            }
            for (int j=f->arity-1; j>=0; j--)
                if (buffer_type(f->payload[j]))
                    emit("if(v.tag==%d) arc(v.data.a%d.p%d,retain);\n",i,i,j);
        }
        emit("}\n");
    }
    if (has_optional) optional_type(RECORD+(int)(r-records));
}

// Postorder includes collection edges to reject recursive ownership.
// Use budgeted storage even for a long chain of forward declarations.
static void order_records(void) {
    Record **stack = resize(NULL,0,record_count,sizeof *stack);
    int depth = 0;
    for (int i=0; i<record_count; i++) {
        if (records[i].emitted) continue;
        stack[depth++] = &records[i];
        while (depth) {
            Record *r = stack[depth-1];
            r->active = true;
            if (!r->enumeration && r->next_field < r->size) {
                Field *f = &r->fields[r->next_field++];
                Type t = f->type;
                if (t < 0) t = wrapped(t);
                else if (t >= SET) t -= SET;
                else if (t >= MAP) t = map_value(t);
                else if (t >= MAP_LIST) t = map_value(list_element(t));
                else if (t >= LIST) t -= LIST;
                if (t < RECORD) continue;
                Record *child = &records[t-RECORD];
                if (child->active) diagnostic(17,f->decl,child->decl,"cyclic record ownership");
                if (!child->emitted) stack[depth++] = child;
                continue;
            }
            emit_record(r);
            r->active = false;
            r->emitted = true;
            depth--;
        }
    }
    resize(stack,record_count,0,sizeof *stack);
}

static bool has_interfaces;
// IoError is declared before functions are collected. Remember possible
// timed calls and shadowing declarations per module, including forward ones.
static unsigned timed_calls[MAX_FILES], timed_declarations[MAX_FILES];
static const unsigned timed_capture_mask = (1u<<11) | (1u<<19) | (1u<<24);

static unsigned timed_name(const char *p) {
    static const char *names[] = {"HttpGet","HttpRead","HttpLocation","HttpServe","HttpStop","HttpCancelled","HttpUnavailable","HttpsGet",
                                  "SqlPool","SqlRequest","SqlCheckout","RunTimed",
                                  "HttpMethod","HttpHeader","HttpBody","HttpStatus","HttpAddHeader","HttpsRequest","HttpTest","RunTimedInput",
                                  "HttpHeaderValues","HttpTestLimited","HttpServeLimited","HttpServeParallel","RunTimedInherit","SqlPoolStrict"};
    for (unsigned i=0; i<sizeof names/sizeof *names; i++) {
        size_t n = strlen(names[i]);
        if (!strncmp(p,names[i],n) && p[n+strspn(p+n," ")] == '(') return 1u<<i;
    }
    return 0;
}

// All host names share a lowercase o at byte two. Only compare suffixes
// at possible prefixes, including inside interpolation expressions.
static void detect_host(const char *s, bool *host) {
    for (const char *p=s; (p=strchr(p,'o')); ++p) {
        if (p == s) continue;
        if (p[-1] == 'I' && !strncmp(p+1,"Error",5)) *host = true;
        if (p[-1] != 'i') continue;
        // Timed child results can also be forwarded directly from a return.
        // A quoted example must not change IoError exhaustiveness.
        unsigned timed = p[1] == 'H' || p[1] == 'S' || p[1] == 'R' ? timed_name(p+1) : 0;
        if (timed && !level && p-s >= 2 && p[-2] == ' ' && s+strcspn(s,"(\"#") > p)
            timed_declarations[module] |= timed;
        if ((timed || !strncmp(p+1,"Tcp",3)) && s+strcspn(s,"\"#") > p) {
            const char *eq = strchr(s,'=');
            static const char keyword[] = "TAKE IT BACK";
            const size_t n = sizeof keyword-1;
            bool forwarded = (timed & timed_capture_mask) && !strncmp(s,keyword,n) &&
                             s+n+strspn(s+n," (") == p-1;
            if (forwarded || (eq && eq+1+strspn(eq+1," ") == p-1)) {
                if (timed) timed_calls[module] |= timed;
                else *host = has_tcp = has_streams = true;
            }
        }
        if (!strncmp(p+1,"StdoutFragment",14) || !strncmp(p+1,"StdoutFlush",11)) has_fragments = true;
        if (!strncmp(p+1,"Native",6)) *host = has_native = true;
        if (!strncmp(p+1,"Sql",3)) *host = has_sql = has_streams = true;
        if (!strncmp(p+1,"WithTemp",8)) *host = has_temporary = true;
        if (!strncmp(p+1,"WithStream",10)) *host = has_scope = has_streams = true;
        if (!strncmp(p+1,"Log",3)) *host = has_logging = true;
        if (!strncmp(p+1,"Tar",3) || !strncmp(p+1,"Zip",3) ||
            !strncmp(p+1,"Untar",5) || !strncmp(p+1,"Unzip",5))
            *host = has_archives = has_lists = true;
        if (!strncmp(p+1,"Png",3))
            *host = has_png = has_streams = has_optional = has_raster = true;
        if (!strncmp(p+1,"Quoted",6)) *host = has_quoted = has_streams = true;
        if (!strncmp(p+1,"Gzip",4) || !strncmp(p+1,"Gunzip",6) ||
            !strncmp(p+1,"Zlib",4) || !strncmp(p+1,"Unzlib",6) ||
            !strncmp(p+1,"Deflate",7) || !strncmp(p+1,"Inflate",7))
            *host = has_compression = has_streams = true;
        if (!strncmp(p+1,"Json",4))
            *host = has_json_stream = has_streams = has_lists = has_maps = has_json = true;
        if (!strncmp(p+1,"Xml",3)) *host = has_xml = has_streams = has_lists = true;
        if (!strncmp(p+1,"Csv",3)) *host = has_csv = has_streams = has_lists = true;
        if (!strncmp(p+1,"Options",7)) *host = has_options = has_lists = true;
        if (!strncmp(p+1,"Run",3)) *host = has_capture = has_lists = true;
        if (!strncmp(p+1,"Fixture",7)) *host = has_fixtures = true;
        if (!strncmp(p+1,"Multipart",9)) *host = has_multipart = has_streams = true;
        if (!strncmp(p+1,"Glob",4))
            *host = has_glob = has_pattern = has_points = has_walk = has_directory = has_filesystem = has_lists = true;
        if (!strncmp(p+1,"Match",5)) *host = has_pattern = has_points = has_lists = true;
        if (!strncmp(p+1,"Walk",4)) *host = has_walk = has_directory = has_filesystem = has_lists = true;
        if (!strncmp(p+1,"Directory",9)) *host = has_directory = has_lists = true;
        if (!strncmp(p+1,"Clean",5) || !strncmp(p+1,"Base",4) ||
            !strncmp(p+1,"Ext",3) || !strncmp(p+1,"Rel",3) ||
            !strncmp(p+1,"Join",4) || !strncmp(p+1,"Kind",4) ||
            !strncmp(p+1,"Size",4) || !strncmp(p+1,"Replace",7)) *host = has_filesystem = true;
        if (!strncmp(p+1,"ReadExact",9) || !strncmp(p+1,"Copy",4) ||
            !strncmp(p+1,"ReadLine",8) || !strncmp(p+1,"Reader",6) || !strncmp(p+1,"Writer",6) ||
            !strncmp(p+1,"ReadChunk",9) || !strncmp(p+1,"WriteChunk",10) ||
            !strncmp(p+1,"ReadSome",8) || !strncmp(p+1,"WriteSome",9) ||
            !strncmp(p+1,"Offset",6) || !strncmp(p+1,"Close",5)) {
            *host = has_streams = true;
        }
        if (!strncmp(p+1,"LookupEnv",9) ||
            !strncmp(p+1,"Argument",8) || !strncmp(p+1,"Read",4) ||
            !strncmp(p+1,"Write",5) || !strncmp(p+1,"Stdout",6) ||
            !strncmp(p+1,"Stderr",6) || !strncmp(p+1,"Status",6)) *host = true;
    }
}

static void collect_records(void) {
    bool host = false, append = false;
    next_line();
    while (level >= 0) {
        detect_host(cur,&host);
        // The preamble precedes body checking and cache lookup. Scan all
        // modules for the member spelling, independent of surrounding spaces.
        if (!append && strstr(cur,"append")) append = true;
        if (!level && take("TRUST ME")) { has_interfaces = true; next_line(); continue; }
        bool enumeration = !level && take("WHAT THE HELL ARE YOU");
        if (level || (!enumeration && !take("WHAT'S IN THIS"))) { next_line(); continue; }
        if (record_count == record_capacity) records = grow(records,&record_capacity,sizeof *records);
        spaces();
        char *start = cur;
        if (take("AFFIRMATIVE") || take("NEGATIVE") || take("IoError")) fail(4,"reserved name");
        int previous = record_index();
        if (previous >= 0) diagnostic(9,expression(start),records[previous].decl,enumeration || records[previous].enumeration ? "duplicate type" : "duplicate record");
        Record *r = &records[record_count];
        r->public = exported;
        r->enumeration = enumeration;
        r->decl = expression(start);
        memcpy(r->name,start,(size_t)(cur-start));
        declaration_site("global",module,r->name,r->decl);
        if (imported(module,r->name)) fail(9,"type shadows import");
        insert_name(&record_names,records,sizeof *records,record_count);
        snprintf(r->ctype,sizeof r->ctype,enumeration ? "Enum%d" : "Record%d",record_count++);
        snprintf(r->optional,sizeof r->optional,"%s?",r->name);
        snprintf(r->wrapper,sizeof r->wrapper,"Opt%s",r->ctype);
        next_line();
    }
    for (int i=0; i<module_count; i++)
        if (timed_calls[i] & ~timed_declarations[i]) {
            unsigned calls = timed_calls[i] & ~timed_declarations[i];
            if (calls & timed_capture_mask) has_timed_capture = has_clocks = true;
            calls &= ~timed_capture_mask;
            if (calls) host = has_streams = true;
            const unsigned header_values = 1u << 20;
            const unsigned server = 120u | (31u << 12) | (1u << 18) | header_values | (7u << 21);
            if (calls & header_values) has_header_values = has_lists = true;
            if (calls & (7u | server | 128u)) has_tcp = true;
            if (calls & ((7u << 8) | (1u << 25))) has_pool = true;
            if (calls & 7u) has_http = true;
            if (calls & server) has_server = true;
            if (calls & (1u << 23)) has_parallel_server = has_listener = has_tasks = true;
            if (calls & ((1u << 3) | (1u << 22))) has_listener = true;
            if (calls & (1u << 17)) has_request = has_lists = has_tcp = has_https = true;
            if (calls & 128u) has_https = true;
        }
    if (has_parallel_server) {
        emit("#define ARNIE_HTTP_THREADS 1\n#include <pthread.h>\n#include <stdatomic.h>\n");
        if (testing) emit("#define ARNIE_HTTP_TESTING 1\n");
    }
    checked_helpers();
    // Source discovery is complete. Choose ARC storage before emitting types.
    if (has_tasks) emit("#define ARNIE_PARALLEL 1\n");
    if (!testing && !benchmarking && !native_profile) emit("#define ARNIE_REUSE 1\n");
    static const char *const strings[] = {
#include "../build/strings.inc"
    };
    for (size_t i=0; i<sizeof strings/sizeof *strings; ++i) emit("%s",strings[i]);
    int declared = record_count;
    if (host) add_io_error();
    rewind_records();
    next_line();
    for (int index=0; index<declared; index++) {
        Record *r = &records[index];
        bool enumeration = r->enumeration;
        while (row < r->decl.line) next_line();
        cur = line + r->decl.column - 1 + strlen(r->name);
        char *start;
        end();
        if (level != 1) fail(2,enumeration ? "expected an indented variant" : "expected an indented field");
        while (level > 0) {
            if (level != 1) fail(2,enumeration ? "unexpected indentation in enum" : "unexpected indentation in record");
            if (r->size == r->capacity) r->fields = grow(r->fields,&r->capacity,sizeof *r->fields);
            Field *f = &r->fields[r->size];
            start = cur;
            if (enumeration) {
                if (take("AFFIRMATIVE") || take("NEGATIVE")) fail(4,"reserved name");
                nominal_name(f->name,false);
            } else name(f->name);
            f->decl = expression(start);
            declaration_site("member",r->decl.line,f->name,f->decl);
            int prior = field_index(r,f->name);
            if (prior >= 0) diagnostic(9,f->decl,r->fields[prior].decl,enumeration ? "duplicate variant" : "duplicate field");
            if (enumeration) {
                variant(f);
                if (more()) fail(5,"unexpected text after variant");
            } else {
                if (!take(":")) fail(17,"expected ':' after field name");
                f->type = parse_type(false);
                if (more()) fail(17,"unexpected text after field type");
            }
            insert_name(&r->names,r->fields,sizeof *r->fields,r->size++);
            next_line();
        }
    }
    if (has_maps || has_lists) {
        emit("static void element_arc(int,void *,int);\n");
        if (has_maps) {
            static const char *const chunks[] = {
#include "../build/map_stats.inc"
                ,
#include "../build/maps.inc"
                ,
#include "../build/sets.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_lists) {
            static const char *const chunks[] = {
#include "../build/lists.inc"
            };
            emit("static int list_managed(int);\n#define LIST_MANAGED list_managed\n");
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_lists && append) emit("%s",
#include "../build/list_reserve.inc"
        );
        if (has_lists && has_sort) emit("%s",
#include "../build/order.inc"
        );
    }
    for (Type t=INT; t<VOID; t++)
        if (has_optional || t == INT || t == STR || (t == BYTES && (has_fields || has_bases || asset_count || has_asset_call)) || (t == FLOAT && has_numeric)) optional_type(t);
    emit_assets();
    order_records();
    if (has_lists) {
        // Only skip known unmanaged types. Other tags keep element_arc dispatch.
        emit("static int list_managed(int type){switch(type){\n");
        emit("case %d: case %d: case %d:\n",INT,BOOL,FLOAT);
        for (int i=0; i<record_count; ++i)
            if (!records[i].managed) emit("case %d:\n",RECORD+i);
        emit("return 0; default: return 1;}}\n");
    }
    if (has_lists || has_maps) {
        emit("static void element_arc(int type,void *item,int retain){");
        if (has_maps && has_lists)
            emit("if(type>=%d && type<%d){arcMap(*(Map *)item,retain);return;}",MAP,SET);
        emit("switch(type){\n");
        emit("case %d: case %d: arc(*(String **)item,retain); break;\n",STR,BYTES);
        for (int i=0; i<record_count; i++)
            if (records[i].managed)
                emit("case %d: arc%s(*(%s *)item,retain); break;\n",RECORD+i,records[i].ctype,records[i].ctype);
        emit("}}\n");
    }
    emit("%s",
#include "../build/bytes.inc"
    );
    if (has_short_bytes || has_text || has_graphemes || has_json) emit("%s",
#include "../build/short_strings.inc"
    );
    if (has_from_ints) emit("%s",
#include "../build/from_ints.inc"
    );
    if (has_random) emit("%s",
#include "../build/random.inc"
    );
    if (has_clocks) {
        static const char *const chunks[] = {
#include "../build/clocks.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_timers) emit("%s",
#include "../build/timers.inc"
    );
    if (has_zones) {
        static const char *const chunks[] = {
#include "../build/zones.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_password) emit("%s",
#include "../build/password.inc"
    );
    if (has_equal_constant_time) emit("%s",
#include "../build/equal_constant_time.inc"
    );
    if (has_hmac_sha256) emit("%s",
#include "../build/hmac_sha256.inc"
    );
    if (has_sha256) emit("%s",
#include "../build/sha256.inc"
    );
    if (has_bases) {
        static const char *const chunks[] = {
#include "../build/bases.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_raster) {
        static const char *const chunks[] = {
#include "../build/raster.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_ip) {
        static const char *const chunks[] = {
#include "../build/ip.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_fields) emit("%s",
#include "../build/fields.inc"
    );
    if (has_points || has_graphemes || has_regex || has_text || has_case || has_character_slice) emit("%s",
#include "../build/next_scalar.inc"
    );
    if (has_character_slice) emit("%s",
#include "../build/character_slice.inc"
    );
    if (has_case) {
        static const char *const chunks[] = {
#include "../build/text_case.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_points || has_graphemes || has_regex || has_text) emit("enum { SCALAR_INT = %d };\n%s",INT,
#include "../build/code_points.inc"
    );
    if (has_graphemes) {
        static const char *const chunks[] = {
#include "../build/graphemes.inc"
        };
        emit("enum { GB_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_table) emit("%s",
#include "../build/table.inc"
    );
    if (has_quote) emit("%s",
#include "../build/quote.inc"
    );
    if (has_urls) {
        static const char *const chunks[] = {
#include "../build/urls.inc"
        };
        emit("enum { URL_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_cookies) {
        static const char *const chunks[] = {
#include "../build/cookies.inc"
        };
        emit("enum { COOKIE_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_mail) {
        static const char *const chunks[] = {
#include "../build/mail.inc"
        };
        emit("enum { MAIL_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_media) {
        static const char *const chunks[] = {
#include "../build/media.inc"
        };
        emit("enum { MEDIA_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_html) {
        static const char *const chunks[] = {
#include "../build/html.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_regex) {
        static const char *const chunks[] = {
#include "../build/regex.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_json || has_logging) {
        static const char *const chunks[] = {
#include "../build/json_text.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_json) {
        static const char *const chunks[] = {
#include "../build/json_values.inc"
        };
        emit("enum { JSON_STRING = %d };\n",STR);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_codec) emit_schemas();
    if (has_toml) {
        static const char *const chunks[] = {
#include "../build/toml.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_text) {
        static const char *const chunks[] = {
#include "../build/string_ops.inc"
        };
        emit("enum { TEXT_STRING = %d, TEXT_BYTES = %d };\n",STR,BYTES);
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_priority) emit("%s",
#include "../build/priority.inc"
    );
    if (has_bits) emit("%s",
#include "../build/bits.inc"
    );
    if (has_decimal) emit("%s",
#include "../build/decimal.inc"
    );
    if (has_numeric) {
        static const char *const chunks[] = {
#include "../build/numeric.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (host) {
        Record *r = &records[io_error-RECORD];
        for (int i=0; i<r->size; i++) {
            emit("static const OptIoError io%sError = {1,{%d}};\n",r->fields[i].name,i);
        }
        if (has_fixtures) {
            static const char *const chunks[] = {
#include "../build/fixtures.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        emit("%s",
#include "../build/io.inc"
        );
        if (has_fragments) emit("%s",
#include "../build/fragments.inc"
        );
        if (has_native) emit("%s",
#include "../build/bindings.inc"
        );
        if (has_options) {
            emit("enum { OPTION_STRING = %d, OPTION_BOOL = %d };\n",STR,BOOL);
            static const char *const chunks[] = {
#include "../build/options.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_timed_capture) emit("#define ARNIE_TIMED_CAPTURE 1\n");
        if (has_capture) {
            static const char *const chunks[] = {
#include "../build/capture.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        // Expose O_NOFOLLOW before any runtime includes fcntl.h.
        if (has_walk || has_temporary) emit("#define _DARWIN_C_SOURCE 1\n");
        if (has_directory || has_xml || has_csv || has_header_values)
            emit("enum { IO_STRING = %d };\ntypedef struct { List r0; OptIoError r1; } IoNames;\n",STR);
        if (has_directory) {
            emit("%s",
#include "../build/directory.inc"
            );
        }
        if (has_filesystem) {
            static const char *const chunks[] = {
#include "../build/filesystem.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_pattern) {
            static const char *const chunks[] = {
#include "../build/pattern.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_pool) emit("#define ARNIE_SQL_POOL 1\n");
        if (has_sql) emit("#define ARNIE_SQL 1\n#include <sqlite3.h>\n");
        if (has_xml) emit("#define ARNIE_XML 1\n");
        if (has_streams) {
            static const char *const chunks[] = {
#include "../build/streams.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_sql) {
            static const char *const chunks[] = {
#include "../build/sqlite.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_pool) {
            static const char *const chunks[] = {
#include "../build/sql_pool.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_tcp) {
            static const char *const chunks[] = {
#include "../build/tcp.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_https) {
            if (has_request) emit("#define ARNIE_HTTPS_REQUEST 1\n");
            static const char *const chunks[] = {
#include "../build/https.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_http) {
            static const char *const chunks[] = {
#include "../build/http.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_archives) {
            emit("enum { ARCH_NAME=%d, ARCH_DATA=%d, ARCH_MODE=%d };\n",STR,BYTES,INT);
            static const char *const chunks[] = {
#include "../build/archives.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_quoted) {
            static const char *const chunks[] = {
#include "../build/quoted.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_png) {
            static const char *const chunks[] = {
#include "../build/png.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_compression) {
            static const char *const chunks[] = {
#include "../build/compression.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_json_stream) {
            static const char *const chunks[] = {
#include "../build/json_stream.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_xml) {
            static const char *const chunks[] = {
#include "../build/xml.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
        if (has_csv) {
            static const char *const chunks[] = {
#include "../build/csv.inc"
            };
            for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
        }
    }
    rewind_records();
}

static void skip_record(void) {
    do next_line(); while (level > 0);
}

static Value construct_enum(Type t, Record *r) {
    if (!take(".")) fail(24,"expected '.' before variant");
    char key[64];
    spaces();
    char *start = cur;
    nominal_name(key,t == io_error);
    int index = field_index(r,key);
    if (index < 0) fail(24,"unknown variant");
    Field *f = &r->fields[index];
    binding_site(expression(start),f->decl,false);
    bool args = take("(");
    if (args && !f->arity) fail(24,"unit variant takes no parentheses");
    if (!args && f->arity) fail(24,"wrong variant arity");
    Value out = {.type=t,.id=++temp};
    emit("%s v%d = {.tag=%d};\n",r->ctype,out.id,index);
    for (int i=0; i<f->arity; i++) {
        if ((i && !take(",")) || take(")")) fail(24,"wrong variant arity");
        Value v = read_value(expr(1));
        if (v.type != f->payload[i]) mismatch(10,v,f->payload[i],f->decl,"payload type mismatch");
        emit("v%d.data.a%d.p%d = v%d;\n",out.id,index,i,v.id);
    }
    if (args && !take(")")) fail(24,"wrong variant arity or missing ')'");
    return out;
}

static bool starts_field(const char *p) {
    while (word(*p)) p++;
    p += strspn(p," ");
    return *p == '=' && p[1] != '=';
}

// Only the projected list and an optional constructor base may borrow
// from the destination when a field is overwritten.
typedef struct {
    int target, reads, input, index, replacement, record;
    long flag;
} RecordUpdate;
static RecordUpdate field_update;

static Value construct(void) {
    Type t = record_type();
    Record *r = &records[t-RECORD];
    if (r->enumeration) return construct_enum(t,r);
    if (!take("(")) fail(5,"expected '(' after record name");
    int *args = resize(NULL,0,r->size,sizeof(int));
    int base = 0;
    if (!take(")")) {
        if (!starts_field(cur)) {
            Value v = expr(1);
            if (!take(",")) fail(24,"record requires named fields");
            v = read_value(v);
            if (v.type != t) mismatch(10,v,t,r->decl,"record base type mismatch");
            base = v.id;
        }
        do {
            char s[64];
            spaces();
            if (!isalpha((unsigned char)*cur)) fail(24,"record requires named fields");
            char *start = cur;
            name(s);
            if (!take("=") || *cur == '=') fail(24,"record requires named fields");
            int i = field_index(r,s);
            if (i < 0) fail(24,"unknown field");
            binding_site(span(start,strlen(s)),r->fields[i].decl,false);
            if (args[i]) fail(24,"duplicate field");
            Type field = r->fields[i].type;
            Value v = contextual(expected_expr(1,field),field);
            if (v.type != field) mismatch(10,v,r->fields[i].type,r->fields[i].decl,"field type mismatch");
            args[i] = v.id;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after fields");
    }
    Value out = {.type=t,.id=++temp};
    emit("%s v%d = {",r->ctype,out.id);
    for (int i=0; i<r->size; i++) {
        if (args[i]) emit("%sv%d",i ? "," : "",args[i]);
        else if (base) emit("%sv%d.f%d",i ? "," : "",base,i);
        else fail(24,"missing field");
    }
    emit("};\n");
    if (field_update.replacement && (!base || base == field_update.target) &&
        field_update.index < r->size && args[field_update.index] == field_update.replacement &&
        field_update.reads == (base ? 2 : 1))
        field_update.record = out.id;
    resize(args,r->size,0,sizeof(int));
    return out;
}

static Value read_field(Value v, const char *s, char *start) {
    if (v.type < RECORD || v.type >= LIST || records[v.type-RECORD].enumeration) fail(10,"field access requires a record");
    Record *r = &records[v.type-RECORD];

    int i = field_index(r,s);
    if (i < 0) fail(24,"unknown field");
    binding_site(span(start,strlen(s)),r->fields[i].decl,false);
    Value out = {.type=r->fields[i].type,.id=++temp,.owner=v.owner ? SCOPE_OWNER : NO_OWNER};
    if (field_update.target && v.id == field_update.target) {
        // These projections cannot borrow from the list being replaced.
        if (out.type == INT || out.type == BOOL || out.type == FLOAT) field_update.reads--;
        else if (out.type >= LIST && out.type < MAP && !field_update.input) {
            field_update.input = out.id;
            field_update.index = i;
        }
    }
    emit("%s v%d = v%d.f%d;\n",ctype_name(out.type),out.id,v.id,i);
    return out;
}
