// Native strings are valid UTF-8. Reader input is checked before token creation.
typedef struct {
    JsonBuffer bytes;
    size_t limit;
    void *source;
    int (*next)(void *);
} JsonInput;
// Typed reads keep only decoded strings and the offset after each closing quote.
typedef struct { String *text; size_t end; } JsonDecoded;
typedef struct {
    JsonDecoded *items;
    size_t count, capacity;
    JsonBuffer scratch;
} JsonStrings;
#define JSON_SITE int line, int column, size_t start, size_t end
typedef struct {
    const char *data;
    size_t size, pos;
    List tokens;
    int line, column; size_t start, end;
    JsonInput *input;
    JsonStrings *strings;
} JsonReader;

static int jsonPeek(JsonReader *r) {
    JsonInput *in = r->input;
    // A number may need one byte of lookahead even at the size limit.
    if (r->pos == r->size && in && r->size <= in->limit) {
        int c = in->next(in->source);
        if (c < 0) return -1;
        jsonAppend(&in->bytes,(char[]){(char)c},1);
        r->data = in->bytes.data;
        r->size = in->bytes.used;
    }
    return r->pos < r->size ? (unsigned char)r->data[r->pos] : -1;
}

static void jsonSpace(JsonReader *r) {
    for (;;) {
        int c = jsonPeek(r);
        if (c != ' ' && c != 9 && c != 10 && c != 13) return;
        ++r->pos;
    }
}

static String *jsonToken(JsonReader *r, const char *data, size_t size) {
    Part part = {data,size};
    String *s = size == 1 ? &byte_strings[(unsigned char)data[0]] :
                           build_string(&part,1,r->line,r->column,r->start,r->end);
    List next = list_append(r->tokens,&s,sizeof s,JSON_STRING);
    arcList(r->tokens,0);
    r->tokens = next;
    arc(s,0);
    return s; // borrowed from the token list
}

static void jsonPunctuation(JsonReader *r) {
    if (!r->strings) jsonToken(r,r->data+r->pos,1);
    ++r->pos;
    jsonSpace(r);
}

static int jsonHex(JsonReader *r) {
    int value = 0;
    for (int i=0; i<4; ++i) {
        int c = jsonPeek(r);
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c -= 'A'-10;
        else if (c >= 'a' && c <= 'f') c -= 'a'-10;
        else return -1;
        value = 16*value+c;
        ++r->pos;
    }
    return value;
}

// Called with the cursor on the character following a backslash.
static const char *jsonEscape(JsonReader *r, JsonBuffer *b) {
    int c = jsonPeek(r);
    if (c != 'u') {
        static const char codes[] = "\"\\/bfnrt";
        static const char decoded[] = "\"\\/\b\f\n\r\t";
        const char *p = c > 0 ? strchr(codes,c) : NULL;
        if (!p) return "escape";
        jsonAppend(b,decoded+(p-codes),1);
        ++r->pos;
        return NULL;
    }
    ++r->pos;
    int cp = jsonHex(r);
    if (cp < 0) return "hex digit";
    if (cp >= 0xdc00 && cp <= 0xdfff) {
        r->pos -= 6;
        return "unpaired surrogate";
    }
    if (cp >= 0xd800 && cp <= 0xdbff) {
        if (jsonPeek(r) != 92) return "low surrogate";
        ++r->pos;
        if (jsonPeek(r) != 'u') { --r->pos; return "low surrogate"; }
        ++r->pos;
        int low = jsonHex(r);
        if (low < 0) return "hex digit";
        if (low < 0xdc00 || low > 0xdfff) {
            r->pos -= 6;
            return "low surrogate";
        }
        cp = 0x10000 + (cp-0xd800)*1024 + low-0xdc00;
    }
    int n = cp < 128 ? 1 : cp < 2048 ? 2 : cp < 65536 ? 3 : 4;
    char bytes[4];
    for (int i=n-1; i>0; --i) {
        bytes[i] = (char)(128 | (cp & 63));
        cp >>= 6;
    }
    bytes[0] = (char)(cp | (int[]){0,0,192,224,240}[n]);
    jsonAppend(b,bytes,n);
    return NULL;
}

static int jsonAddKey(Map *keys, String *s) {
    if (map_find(*keys,(MapKey){.text=s})) return 0;
    Map next = map_put(*keys,s,&s,sizeof s,JSON_STRING);
    arcMap(*keys,0);
    *keys = next;
    return 1;
}

static String *jsonSaveString(JsonReader *r, JsonBuffer b) {
    JsonStrings *strings = r->strings;
    if (strings->count == strings->capacity) {
        if (strings->capacity > SIZE_MAX/2/sizeof(JsonDecoded)) abort();
        strings->capacity = strings->capacity ? 2*strings->capacity : 4;
        strings->items = realloc(strings->items,strings->capacity*sizeof(JsonDecoded));
        if (!strings->items) abort();
    }
    Part part = {b.used ? b.data : "",b.used};
    String *s = build_string(&part,1,r->line,r->column,r->start,r->end);
    strings->items[strings->count++] = (JsonDecoded){s,r->pos};
    return s;
}

static const char *jsonString(JsonReader *r, Map *keys) {
    size_t opening = r->pos++;
    JsonStrings *strings = r->strings;
    JsonBuffer b = strings ? strings->scratch : (JsonBuffer){0};
    b.used = 0;
    if (!strings) jsonText(&b,"s:");
    const char *error = NULL;
    for (;;) {
        int c = jsonPeek(r);
        if (c < 32) {
            error = c < 0 ? "closing quote" : "control";
            break;
        }
        ++r->pos;
        if (c == 34) {
            String *s = strings ? jsonSaveString(r,b) : jsonToken(r,b.data,b.used);
            if (keys && !jsonAddKey(keys,s)) {
                r->pos = opening;
                error = "duplicate key";
            }
            break;
        }
        if (c == 92) {
            error = jsonEscape(r,&b);
            if (error) break;
        } else if (r->input && c >= 128) {
            size_t from = r->pos-1;
            size_t width = c < 224 ? 2 : c < 240 ? 3 : 4;
            while (r->pos-from < width && (jsonPeek(r) & 192) == 128) ++r->pos;
            if (r->pos > r->input->limit) { error = "size"; break; }
            if (utf8_length((const unsigned char *)r->data+from,r->pos-from) < 0) {
                r->pos = from;
                error = "invalid UTF-8";
                break;
            }
            jsonAppend(&b,r->data+from,width);
        } else jsonAppend(&b,r->data+r->pos-1,1);
    }
    if (strings) strings->scratch = b;
    else free(b.data);
    return error;
}

static int jsonDigits(JsonReader *r) {
    size_t start = r->pos;
    while (jsonPeek(r) >= '0' && jsonPeek(r) <= '9') ++r->pos;
    return r->pos != start;
}

static const char *jsonScanAtom(JsonReader *r) {
    int c = jsonPeek(r);
    const char *word = c == 't' ? "true" : c == 'f' ? "false" : c == 'n' ? "null" : NULL;
    if (word) {
        while (*word) {
            if (jsonPeek(r) != *word++) return "literal";
            ++r->pos;
        }
    } else {
        if (c == '-') ++r->pos;
        if (jsonPeek(r) == '0') {
            ++r->pos;
            if (jsonPeek(r) >= '0' && jsonPeek(r) <= '9') return "leading zero";
        } else if (!jsonDigits(r)) return c == '-' ? "digit" : "value";
        if (jsonPeek(r) == '.') {
            ++r->pos;
            if (!jsonDigits(r)) return "digit";
        }
        if (jsonPeek(r) == 'e' || jsonPeek(r) == 'E') {
            ++r->pos;
            if (jsonPeek(r) == '-' || jsonPeek(r) == '+') ++r->pos;
            if (!jsonDigits(r)) return "digit";
        }
    }
    return NULL;
}

static const char *jsonAtom(JsonReader *r) {
    size_t from = r->pos;
    const char *error = jsonScanAtom(r);
    if (error) return error;
    if (!r->strings) jsonToken(r,r->data+from,r->pos-from);
    return NULL;
}

static const char *jsonValue(JsonReader *r, int depth) {
    int c = jsonPeek(r);
    if (c == 34) return jsonString(r,NULL);
    if (c != '[' && c != '{') return jsonAtom(r);
    if (depth == 64) return "depth";
    int close = c == '[' ? ']' : '}';
    jsonPunctuation(r);
    Map keys = {0};
    const char *error = NULL;
    if (jsonPeek(r) != close) for (;;) {
        if (c == '{') {
            if (jsonPeek(r) != 34) { error = "key"; break; }
            error = jsonString(r,&keys);
            if (error) break;
            jsonSpace(r);
            if (jsonPeek(r) != ':') { error = "colon"; break; }
            jsonPunctuation(r);
        }
        error = jsonValue(r,depth+1);
        if (error) break;
        jsonSpace(r);
        if (jsonPeek(r) == close) break;
        if (jsonPeek(r) != ',') { error = "comma"; break; }
        jsonPunctuation(r);
    }
    arcMap(keys,0);
    if (!error) {
        if (!r->strings) jsonToken(r,r->data+r->pos,1);
        ++r->pos;
    }
    return error;
}

static const char *jsonRead(JsonReader *r) {
    jsonSpace(r);
    const char *error = jsonValue(r,0);
    if (error) return error;
    jsonSpace(r);
    return r->pos == r->size ? NULL : "trailing";
}

static List jsonParse(String *s, JSON_SITE) {
    JsonReader r = {s->bytes,s->length,0,{0},line,column,start,end,NULL,NULL};
    if (!jsonRead(&r)) return r.tokens;
    arcList(r.tokens,0);
    return (List){0};
}

static OptString jsonError(String *s, JSON_SITE) {
    JsonReader r = {s->bytes,s->length,0,{0},line,column,start,end,NULL,NULL};
    const char *error = jsonRead(&r);
    arcList(r.tokens,0);
    if (!error) return (OptString){0};
    char message[80];
    int n = snprintf(message,sizeof message,"byte %zu: %s",r.pos,error);
    if (n < 0 || n >= (int)sizeof message) abort();
    Part part = {message,(size_t)n};
    return (OptString){1,build_string(&part,1,line,column,start,end)};
}

typedef struct {
    List tokens;
    int64_t pos;
    JsonBuffer output;
} JsonEncoder;

static String *jsonCurrent(JsonEncoder *e) {
    if (e->pos == e->tokens.length) return NULL;
    return ((String **)e->tokens.store->items)[e->pos];
}

static int jsonTake(JsonEncoder *e, char c) {
    String *s = jsonCurrent(e);
    if (!s || s->length != 1 || s->bytes[0] != c) return 0;
    jsonAppend(&e->output,&c,1);
    ++e->pos;
    return 1;
}

static int jsonTagged(String *s) {
    return s && s->length >= 2 && !memcmp(s->bytes,"s:",2);
}

static void jsonEncodeString(JsonEncoder *e, String *s) {
    String text = {.bytes=s->bytes+2,.length=s->length-2};
    jsonQuote(&e->output,&text);
    ++e->pos;
}

static int jsonEncodeValue(JsonEncoder *e, int depth) {
    String *s = jsonCurrent(e);
    if (!s) return 0;
    if (jsonTagged(s)) {
        jsonEncodeString(e,s);
        return 1;
    }
    int object = jsonTake(e,'{');
    if (!object && !jsonTake(e,'[')) {
        // Scan exactly one token. Never skip space or join adjacent atoms.
        JsonReader atom = {.data=s->bytes,.size=s->length};
        if (jsonScanAtom(&atom) || atom.pos != atom.size) return 0;
        jsonAppend(&e->output,s->bytes,s->length);
        ++e->pos;
        return 1;
    }
    if (depth == 64) return 0;
    char close = object ? '}' : ']';
    if (jsonTake(e,close)) return 1;
    Map keys = {0};
    int valid = 0;
    for (;;) {
        if (object) {
            String *key = jsonCurrent(e);
            if (!jsonTagged(key) || !jsonAddKey(&keys,key)) break;
            jsonEncodeString(e,key);
            if (!jsonTake(e,':')) break;
        }
        if (!jsonEncodeValue(e,depth+1)) break;
        if (jsonTake(e,close)) { valid = 1; break; }
        if (!jsonTake(e,',')) break;
    }
    arcMap(keys,0);
    return valid;
}

static OptString jsonEncode(List tokens, JSON_SITE) {
    JsonEncoder e = {.tokens=tokens};
    int valid = jsonEncodeValue(&e,0) && e.pos == tokens.length;
    JsonBuffer b = e.output;
    Part part = {b.data,b.used};
    String *out = valid ? build_string(&part,1,line,column,start,end) : NULL;
    free(b.data);
    return (OptString){valid,out};
}
#undef JSON_SITE
