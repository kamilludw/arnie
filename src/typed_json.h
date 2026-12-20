// Schemas refer to concrete C members, including optional wrapper offsets.
// A nonzero tag width selects a tagged array instead of an object.
typedef struct { int type; size_t offset, value; } JsonSlot;
typedef struct { const char *name; int count; const JsonSlot *slots; } JsonMember;
typedef struct { size_t tag; int count; const JsonMember *members; } JsonSchema;
static const JsonSchema *jsonSchema(int type);

typedef struct {
    JsonReader reader;
    String **next;
    JsonBuffer path;
    const char *error;
} JsonCursor;

static int jsonFail(JsonCursor *c, const char *error) {
    c->error = error;
    return 0;
}

static int jsonIs(String *s, const char *text) {
    return s->length == strlen(text) && !memcmp(s->bytes,text,s->length);
}

static int jsonMember(const JsonSchema *schema, String *key) {
    if (key->length < 2 || key->bytes[0] != 's') return -1;
    for (int i=0; i<schema->count; ++i) {
        const char *name = schema->members[i].name;
        if (strlen(name) == key->length-2 && !memcmp(key->bytes+2,name,key->length-2)) return i;
    }
    return -1;
}

static int jsonGet(JsonCursor *, int, void *);

// jsonRead has already checked punctuation, key uniqueness and depth.
static int jsonObject(JsonCursor *c, const JsonSchema *schema, char *out) {
    unsigned char *seen = calloc(schema->count,1);
    if (!seen) abort();
    while (!jsonIs(*c->next,"}")) {
        int i = jsonMember(schema,*c->next);
        if (i < 0) { jsonFail(c,"unknown field"); break; }
        c->next += 2;
        seen[i] = 1;
        const JsonMember *field = schema->members+i;
        size_t mark = c->path.used;
        jsonText(&c->path,".");
        jsonText(&c->path,field->name);
        JsonSlot s = field->slots[0];
        char *target = out+s.offset;
        if (s.value && jsonIs(*c->next,"null")) ++c->next;
        else {
            if (s.value) *(int *)target = 1;
            if (!jsonGet(c,s.type,target+s.value)) break;
        }
        c->path.used = mark;
        if (jsonIs(*c->next,",")) ++c->next;
    }
    if (!c->error) {
        ++c->next;
        for (int i=0; i<schema->count; ++i) if (!seen[i]) {
            jsonText(&c->path,".");
            jsonText(&c->path,schema->members[i].name);
            jsonFail(c,"missing");
            break;
        }
    }
    free(seen);
    return !c->error;
}

static int jsonVariant(JsonCursor *c, const JsonSchema *schema, char *out) {
    int index = jsonMember(schema,*c->next);
    if (index < 0) {
        jsonText(&c->path,"[0]");
        return jsonFail(c,"unknown variant");
    }
    ++c->next;
    if (schema->tag == 1) *(uint8_t *)out = (uint8_t)index;
    else if (schema->tag == 2) *(uint16_t *)out = (uint16_t)index;
    else *(uint32_t *)out = (uint32_t)index;
    const JsonMember *variant = schema->members+index;
    for (int j=0; j<variant->count; ++j) {
        size_t mark = c->path.used;
        char path[32];
        snprintf(path,sizeof path,"[%d]",j+1);
        jsonText(&c->path,path);
        if (jsonIs(*c->next,",")) ++c->next;
        JsonSlot s = variant->slots[j];
        if (!jsonGet(c,s.type,out+s.offset)) return 0;
        c->path.used = mark;
    }
    if (!jsonIs(*c->next,"]")) return jsonFail(c,"extra payload");
    ++c->next;
    return 1;
}

static int jsonGet(JsonCursor *c, int type, void *out) {
    String **token = c->next++;
    String *s = *token;
    if (type == J_INT) {
        OptInt n = parse_int(s);
        if (!n.present) return jsonFail(c,"expected int");
        *(int64_t *)out = n.value;
    } else if (type == J_BOOL || type == J_BIT) {
        int b = jsonIs(s,"true");
        if (!b && !jsonIs(s,"false")) return jsonFail(c,"expected bool");
        if (type == J_BIT) *(uint8_t *)out = (uint8_t)b;
        else *(int64_t *)out = b;
    } else if (type == J_FLOAT) {
        char *end;
        double n = strtod(s->bytes,&end);
        if (end != s->bytes+s->length || !isfinite(n)) return jsonFail(c,"expected float");
        *(double *)out = n;
    } else if (type == JSON_STRING) {
        if (s->length < 2 || s->bytes[0] != 's') return jsonFail(c,"expected string");
        // The private token list owns every decoded string until commit.
        Part part = {s->bytes+2,s->length-2};
        *token = build_string(&part,1,c->reader.line,c->reader.column,c->reader.start,c->reader.end);
        arc(s,0);
        *(String **)out = *token;
    } else {
        const JsonSchema *schema = jsonSchema(type);
        if (schema->tag) {
            if (!jsonIs(s,"[")) return jsonFail(c,"expected array");
            return jsonVariant(c,schema,out);
        }
        if (!jsonIs(s,"{")) return jsonFail(c,"expected object");
        return jsonObject(c,schema,out);
    }
    return 1;
}

#define CODEC_SITE int line, int column, size_t start, size_t end
static OptString jsonLoad(String *source, int type, void *out, CODEC_SITE) {
    JsonCursor c = {.reader={source->bytes,source->length,0,{0},line,column,start,end,NULL}};
    const char *error = jsonRead(&c.reader);
    if (error) {
        char message[80];
        snprintf(message,sizeof message,"byte %zu: %s",c.reader.pos,error);
        jsonText(&c.path,message);
    } else {
        c.next = (String **)c.reader.tokens.store->items;
        jsonText(&c.path,"$");
        if (!jsonGet(&c,type,out)) {
            jsonText(&c.path,": ");
            jsonText(&c.path,c.error);
        } else element_arc(type,out,1);
    }
    Part part = {c.path.data,c.path.used};
    String *issue = error || c.error ? build_string(&part,1,line,column,start,end) : NULL;
    free(c.path.data);
    arcList(c.reader.tokens,0);
    return (OptString){issue != NULL,issue};
}

static int jsonPut(JsonBuffer *b, int type, const void *in, int depth) {
    char number[32];
    if (type == J_INT) {
        snprintf(number,sizeof number,"%lld",(long long)*(const int64_t *)in);
        jsonText(b,number);
    } else if (type == J_BOOL || type == J_BIT) {
        int value = type == J_BIT ? *(const uint8_t *)in : *(const int64_t *)in;
        jsonText(b,value ? "true" : "false");
    } else if (type == J_FLOAT) {
        double value = *(const double *)in;
        if (!isfinite(value)) return 0;
        jsonText(b,float_part(number,value).bytes);
    } else if (type == JSON_STRING) jsonQuote(b,*(String *const *)in);
    else {
        if (depth == 64) return 0;
        const JsonSchema *schema = jsonSchema(type);
        int tag = -1;
        if (schema->tag) {
            tag = schema->tag == 1 ? *(const uint8_t *)in :
                  schema->tag == 2 ? *(const uint16_t *)in : *(const uint32_t *)in;
        }
        jsonText(b,tag < 0 ? "{" : "[");
        for (int i=0; i<schema->count; ++i) {
            if (tag >= 0 && tag != i) continue;
            const JsonMember *field = schema->members+i;
            if (tag < 0 && i) jsonText(b,",");
            jsonText(b,"\"");
            jsonText(b,field->name);
            jsonText(b,"\"");
            for (int j=0; j<field->count; ++j) {
                JsonSlot s = field->slots[j];
                const char *src = (const char *)in+s.offset;
                jsonText(b,tag < 0 ? ":" : ",");
                if (s.value && !*(const int *)src) jsonText(b,"null");
                else if (!jsonPut(b,s.type,src+s.value,depth+1)) return 0;
            }
        }
        jsonText(b,tag < 0 ? "}" : "]");
    }
    return 1;
}

static OptString jsonWrite(int type, const void *in, CODEC_SITE) {
    JsonBuffer b = {0};
    int ok = jsonPut(&b,type,in,0);
    Part part = {b.data,b.used};
    String *value = ok ? build_string(&part,1,line,column,start,end) : NULL;
    free(b.data);
    return (OptString){ok,value};
}
#undef CODEC_SITE
