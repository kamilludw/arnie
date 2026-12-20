// Flat manifest parser. Offsets refer to original UTF-8 bytes, including CRLF.
static char tomlLower(char c) {
    return c >= 'A' && c <= 'Z' ? c + ('a'-'A') : c;
}

static int tomlKey(int c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
           (c >= '0' && c <= '9') || c == '_' || c == '-';
}

static int tomlField(const JsonSchema *schema, const char *key, size_t n) {
    for (int i=0; i<schema->count; ++i) {
        const char *name = schema->members[i].name;
        size_t j = 0;
        while (j < n && name[j] && tomlLower(name[j]) == key[j]) ++j;
        if (j == n && !name[j]) return i;
    }
    return -1;
}

static void tomlSpace(JsonReader *r) {
    while (jsonPeek(r) == ' ' || jsonPeek(r) == 9) ++r->pos;
}

static String *tomlString(JsonReader *r) {
    JsonBuffer b = {0};
    String *value = NULL;
    ++r->pos;
    while (r->pos < r->size) {
        int c = jsonPeek(r);
        ++r->pos;
        if (c == 34) {
            Part part = {b.used ? b.data : "",b.used};
            value = build_string(&part,1,r->line,r->column,r->start,r->end);
            break;
        }
        if (c < 32 || c == 127) break;
        if (c == 92) {
            // JSON also permits escaped slash and UTF-16 surrogate pairs.
            size_t mark = r->pos;
            if (jsonPeek(r) == '/') { ++r->pos; break; }
            if (jsonEscape(r,&b) || r->pos-mark > 5) break;
        } else jsonAppend(&b,r->data+r->pos-1,1);
    }
    free(b.data);
    return value;
}

static const char *tomlValue(JsonReader *r, int type, char *out) {
    if (type == JSON_STRING && jsonPeek(r) == 34) {
        *(String **)out = tomlString(r);
        return *(String **)out ? NULL : "invalid string";
    }
    size_t mark = r->pos;
    while (jsonPeek(r) > 32 && jsonPeek(r) != '#') ++r->pos;
    String word = {.bytes=r->data+mark,.length=r->pos-mark};
    if (type == JSON_STRING) return "expected string";
    if (type == J_BOOL) {
        int b = jsonIs(&word,"true");
        if (!b && !jsonIs(&word,"false")) return "expected bool";
        *(int64_t *)out = b;
    } else {
        size_t sign = word.length && word.bytes[0] == '-';
        if (word.length > sign+1 && word.bytes[sign] == '0') return "expected int";
        OptInt n = parse_int(&word);
        if (!n.present) return "expected int";
        *(int64_t *)out = n.value;
    }
    return NULL;
}

static OptString tomlLoad(String *source, int type, void *output, int line, int column,
                          size_t start, size_t end) {
    char *out = output;
    JsonReader r = {source->bytes,source->length,0,{0},line,column,start,end};
    const JsonSchema *schema = jsonSchema(type);
    unsigned char *seen = calloc(schema->count,1);
    if (!seen) abort();
    const char *error = NULL, *missing = NULL;
    size_t from = 0;
    while (r.pos < r.size) {
        tomlSpace(&r);
        from = r.pos;
        while (tomlKey(jsonPeek(&r))) ++r.pos;
        if (from != r.pos) {
            int i = tomlField(schema,r.data+from,r.pos-from);
            if (i < 0) { error = "unknown key"; break; }
            if (seen[i]) { error = "duplicate key"; break; }
            tomlSpace(&r);
            from = r.pos;
            if (jsonPeek(&r) != '=') { error = "expected ="; break; }
            ++r.pos;
            tomlSpace(&r);
            from = r.pos;
            JsonSlot slot = schema->members[i].slots[0];
            error = tomlValue(&r,slot.type,out+slot.offset);
            if (error) break;
            seen[i] = 1;
            tomlSpace(&r);
        } else if (r.pos < r.size && jsonPeek(&r) != '#' && jsonPeek(&r) != 10 && jsonPeek(&r) != 13) {
            ++r.pos;
            error = "expected key";
            break;
        }
        if (jsonPeek(&r) == '#') {
            while ((jsonPeek(&r) >= 32 && jsonPeek(&r) != 127) || jsonPeek(&r) == 9) ++r.pos;
        }
        if (r.pos == r.size) break;
        from = r.pos++;
        if (r.data[from] == 13 && jsonPeek(&r) == 10) ++r.pos;
        else if (r.data[from] != 10) { error = "expected newline"; break; }
    }
    if (!error) {
        for (int i=0; i<schema->count; ++i) if (!seen[i]) {
            from = r.pos;
            error = "missing ";
            missing = schema->members[i].name;
            break;
        }
    }
    String *issue = NULL;
    if (error) {
        // The caller only takes ownership on complete success.
        for (int i=0; i<schema->count; ++i) {
            JsonSlot slot = schema->members[i].slots[0];
            if (seen[i] && slot.type == JSON_STRING) arc(*(String **)(out+slot.offset),0);
        }
        char range[64];
        snprintf(range,sizeof range,"bytes %zu..%zu: ",from,r.pos);
        Part parts[] = {{range,strlen(range)},{error,strlen(error)},{missing,missing ? strlen(missing) : 0}};
        issue = build_string(parts,missing ? 3 : 2,line,column,start,end);
    }
    free(seen);
    return (OptString){issue != NULL,issue};
}

static OptString tomlWrite(int type, const void *in, int line, int column, size_t start, size_t end) {
    const JsonSchema *schema = jsonSchema(type);
    JsonBuffer b = {0};
    for (int i=0; i<schema->count; ++i) {
        const JsonMember *field = schema->members+i;
        for (const char *p=field->name; *p; ++p) {
            char c = tomlLower(*p);
            jsonAppend(&b,&c,1);
        }
        jsonText(&b," = ");
        JsonSlot slot = field->slots[0];
        const char *src = (const char *)in+slot.offset;
        if (slot.type == JSON_STRING) {
            size_t mark = b.used;
            jsonQuote(&b,*(String *const *)src);
            // TOML disallows raw DEL. Expand only the affected string.
            if (memchr(b.data+mark,127,b.used-mark)) {
                JsonBuffer escaped = {0};
                for (size_t j=mark; j<b.used; ++j) {
                    if (b.data[j] == 127) jsonText(&escaped,"\\u007f");
                    else jsonAppend(&escaped,b.data+j,1);
                }
                b.used = mark;
                jsonAppend(&b,escaped.data,escaped.used);
                free(escaped.data);
            }
        } else jsonPut(&b,slot.type,src,0);
        jsonText(&b,"\n");
    }
    Part part = {b.data,b.used};
    String *value = build_string(&part,1,line,column,start,end);
    free(b.data);
    return (OptString){1,value};
}
