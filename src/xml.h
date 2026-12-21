// All cursor positions refer to raw input. Decoding only shortens a field.
typedef struct XmlReader {
    char names[64][256], data[65537];
    size_t depth, pos;
    int pending, seen;
    int64_t base;
    const char *issue;
} XmlReader;

static int xmlSpace(int c) { return c == 32 || c == 9 || c == 10 || c == 13; }

static void xmlPush(List *out, const char *p, size_t n) {
    Part part = {p,n};
    String *value = build_string(&part,1,0,0,0,0);
    List next = list_append(*out,&value,sizeof value,IO_STRING);
    arc(value,0);
    arcList(*out,0);
    *out = next;
}

static const char *xmlName(XmlReader *x, char *name) {
    size_t start = x->pos;
    int first = 1, colon = 0;
    for (;;) {
        int c = x->data[x->pos];
        if (c == ':' && !first) {
            if (colon) return "name";
            first = colon = 1;
        } else if (c == '_' || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) {
            first = 0;
        } else if (first) return "name";
        else if (c != '-' && c != '.' && (c < '0' || c > '9')) break;
        if (x->pos-start == 255) return "name";
        ++x->pos;
    }
    memcpy(name,x->data+start,x->pos-start);
    name[x->pos-start] = 0;
    return NULL;
}

static int xmlEntity(XmlReader *x, char *out) {
    char *p = x->data+x->pos+1;
    static const char *const predefined[] = {"amp;","lt;","gt;","quot;","apos;"};
    for (int i=0; i<5; ++i) {
        size_t n = strlen(predefined[i]);
        if (!strncmp(p,predefined[i],n)) {
            x->pos += n+1;
            *out = "&<>\"'"[i];
            return 1;
        }
    }
    if (*p != '#') return 0;
    int base = *++p == 'x' ? 16 : 10;
    if (base == 16) ++p;
    int cp = 0;
    for (; *p != ';'; ++p) {
        int d = *p >= '0' && *p <= '9' ? *p-'0' :
                *p >= 'a' && *p <= 'f' ? *p-'a'+10 :
                *p >= 'A' && *p <= 'F' ? *p-'A'+10 : 16;
        if (d >= base || (cp = cp*base+d) > 0x10ffff) return 0;
    }
    if ((cp < 32 && !xmlSpace(cp)) || (cp >= 0xd800 && cp <= 0xdfff) ||
        cp == 0xfffe || cp == 0xffff) return 0;
    x->pos = (size_t)(p-x->data)+1;
    if (cp < 128) { *out = (char)cp; return 1; }
    int n = cp < 2048 ? 2 : cp < 65536 ? 3 : 4;
    for (int i=n-1; i; --i) {
        out[i] = (char)(128 | (cp & 63));
        cp >>= 6;
    }
    *out = (char)((n == 2 ? 192 : n == 3 ? 224 : 240) | cp);
    return n;
}

static const char *xmlValue(XmlReader *x, List *out, int quote) {
    char *s = x->data;
    size_t start = x->pos, end = start;
    while (s[x->pos] != quote) {
        unsigned char c = (unsigned char)s[x->pos];
        if (!c || c == '<' || (c < 32 && !xmlSpace(c))) return "character";
        if (!quote && !strncmp(s+x->pos,"]]>",3)) return "character";
        if (c == '&') {
            int n = xmlEntity(x,s+end);
            if (!n) return "entity";
            end += n;
        } else if (c >= 128) {
            size_t n = c < 224 ? 2 : c < 240 ? 3 : 4;
            unsigned char *p = (unsigned char *)s+x->pos;
            if (n > 65536-x->pos || utf8_length(p,n) != 1) return "invalid UTF-8";
            if (c == 239 && p[1] == 191 && p[2] >= 190) return "character";
            memmove(s+end,p,n);
            x->pos += n;
            end += n;
        } else {
            ++x->pos;
            if (c == 13) {
                if (s[x->pos] == 10) ++x->pos;
                c = 10;
            }
            s[end++] = quote && xmlSpace(c) ? ' ' : (char)c;
        }
    }
    xmlPush(out,s+start,end-start);
    return NULL;
}

static const char *xmlTag(XmlReader *x, List *out) {
    char *s = x->data, name[256], attrs[64][256];
    int closing = s[1] == '/';
    if (!closing && x->depth == 64) return "depth";
    if (!closing && !x->depth && x->seen) return "multiple roots";
    x->pos = closing ? 2 : 1;
    const char *err = xmlName(x,name);
    if (err) return err;
    if (closing && (!x->depth || strcmp(x->names[x->depth-1],name))) {
        x->pos = 2;
        return "mismatch";
    }
    xmlPush(out,closing ? "end" : "start",closing ? 3 : 5);
    xmlPush(out,name,strlen(name));
    for (int i=0;; ++i) {
        size_t before = x->pos;
        while (xmlSpace(s[x->pos])) ++x->pos;
        if (s[x->pos] == '>') break;
        if (closing) return "end tag";
        if (s[x->pos] == '/') {
            if (s[++x->pos] != '>') return "empty tag";
            x->pending = 1;
            break;
        }
        if (before == x->pos) return "attribute";
        if (i == 64) return "attributes";
        size_t start = x->pos;
        err = xmlName(x,attrs[i]);
        if (err) return err;
        for (int j=0; j<i; ++j) {
            if (!strcmp(attrs[j],attrs[i])) {
                x->pos = start;
                return "duplicate attribute";
            }
        }
        xmlPush(out,attrs[i],strlen(attrs[i]));
        while (xmlSpace(s[x->pos])) ++x->pos;
        if (s[x->pos] != '=') return "attribute";
        ++x->pos;
        while (xmlSpace(s[x->pos])) ++x->pos;
        int quote = s[x->pos];
        if (quote != 34 && quote != 39) return "quote";
        ++x->pos;
        err = xmlValue(x,out,quote);
        if (err) return err;
        ++x->pos;
    }
    if (closing) --x->depth;
    else strcpy(x->names[x->depth++],name);
    x->seen = 1;
    return NULL;
}

static const char *xmlNext(Stream *s, XmlReader *x, List *out) {
    if (x->pending) {
        const char *name = x->names[--x->depth];
        x->pending = 0;
        xmlPush(out,"end",3);
        xmlPush(out,name,strlen(name));
        return NULL;
    }
    int c;
    do {
        x->base = s->offset;
        c = ioReadByte(s);
        if (c == 10) ++s->line;
    } while (!x->depth && xmlSpace(c));
    x->pos = 0;
    if (c == EOF) return x->depth ? "unclosed element" : x->seen ? NULL : "missing root";
    int tag = c == '<', quote = 0;
    if (!tag && !x->depth) return "outside root";
    while (c != EOF) {
        if (!tag && c == '<') {
            if (ungetc(c,s->file) == EOF) s->failed = 1;
            else --s->offset;
            break;
        }
        if (x->pos == 65536) return "size";
        if (!c) return "character";
        if (tag && x->pos == 1 && (c == '!' || c == '?')) return "markup";
        x->data[x->pos++] = (char)c;
        if (tag) {
            if (quote) {
                if (quote == c) quote = 0;
            } else if (c == 39 || c == 34) quote = c;
            else if (c == '>') break;
        }
        c = ioReadByte(s);
        if (c == 10) ++s->line;
    }
    x->data[x->pos] = 0;
    x->pos = 0;
    if (tag) return xmlTag(x,out);
    xmlPush(out,"text",4);
    return xmlValue(x,out,0);
}

static IoNames ioXmlRead(int64_t id) {
    Stream *s = ioFile(id);
    if (!s || s->writing) return (IoNames){{0},ioArgumentError};
    if (!s->xml && !(s->xml = calloc(1,sizeof *s->xml))) abort();
    XmlReader *x = s->xml;
    IoNames out = {0};
    if (!s->failed && !x->issue) x->issue = xmlNext(s,x,&out.r0);
    if (!s->failed && !x->issue) return out;
    arcList(out.r0,0);
    return (IoNames){{0},s->failed ? ioReadError : ioEncodingError};
}

static IoResult ioXmlIssue(int64_t id) {
    Stream *s = ioFile(id);
    if (!s || s->writing) return (IoResult){&ioEmpty,ioArgumentError};
    XmlReader *x = s->xml;
    if (s->failed || !x || !x->issue) return (IoResult){&ioEmpty,{0}};
    char buf[128];
    int n = snprintf(buf,sizeof buf,"byte %lld: %s",(long long)x->base+(long long)x->pos,x->issue);
    if (n < 0 || (size_t)n >= sizeof buf) abort();
    Part p = {buf,(size_t)n};
    return (IoResult){build_string(&p,1,0,0,0,0),{0}};
}
