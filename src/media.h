// A bounded, writable copy keeps folded names and unescaped values private.
enum { MEDIA_BYTES = 16384, MEDIA_PARAMS = 64 };
typedef struct { Part name, value; int quote; } MediaParam;
typedef struct {
    char data[MEDIA_BYTES];
    Part type;
    MediaParam params[MEDIA_PARAMS];
    size_t count, length;
} Media;

#define MEDIA_SITE int line, int column, size_t start, size_t end
#define MEDIA_AT line,column,start,end

static int media_token(int c) {
    return (c>='0' && c<='9') || (c>='a' && c<='z') || (c>='A' && c<='Z') ||
           (c && strchr("!#$%&'*+-.^_|~`",c));
}

static char media_lower(char c) {
    return c>='A' && c<='Z' ? c+('a'-'A') : c;
}

static int media_type(Media *m, size_t n) {
    size_t slash = 0;
    for (size_t i=0; i<n; i++) {
        if (m->data[i]=='/') {
            if (slash || !i || i+1==n) return 0;
            slash = i;
        } else if (!media_token(m->data[i])) return 0;
        m->data[i] = media_lower(m->data[i]);
    }
    m->type = (Part){m->data,n};
    m->length = n;
    m->count = 0;
    return slash!=0;
}

// Validate before allocating any list items. Count the exact encoded bytes.
static int media_add(Media *m, char *name, size_t n, Part value) {
    if (!n || m->count==MEDIA_PARAMS) return 0;
    for (size_t i=0; i<n; i++) {
        if (!media_token(name[i]) || name[i]=='*') return 0;
        name[i] = media_lower(name[i]);
    }
    MediaParam item = {{name,n},value,!value.length};
    m->length += 3+n+value.length;
    for (size_t i=0; i<value.length; i++) {
        int c = value.bytes[i];
        if (c<32 || c>126) return 0;
        if (!media_token(c)) item.quote = 1;
        if (c=='"' || c==92) m->length++;
    }
    if (item.quote) m->length += 2;
    if (m->length>MEDIA_BYTES) return 0;
    size_t pos = m->count;
    while (pos) {
        Part prev = m->params[pos-1].name;
        int cmp = memcmp(name,prev.bytes,n<prev.length?n:prev.length);
        if (!cmp && n==prev.length) return 0;
        if (cmp>0 || (!cmp && n>prev.length)) break;
        m->params[pos] = m->params[pos-1];
        pos--;
    }
    m->params[pos] = item;
    m->count++;
    return 1;
}

static size_t media_space(const char *p, size_t n, size_t i) {
    while (i<n && (p[i]==' ' || p[i]==9)) i++;
    return i;
}

static int media_read(Media *m, String *s) {
    size_t n = s->length;
    if (n>MEDIA_BYTES) return 0;
    char *p = m->data;
    size_t skip = media_space(s->bytes,n,0);
    n -= skip;
    memcpy(p,s->bytes+skip,n);
    size_t i = 0;
    while (i<n && (media_token(p[i]) || p[i]=='/')) i++;
    if (!media_type(m,i)) return 0;
    for (;;) {
        i = media_space(p,n,i);
        if (i==n) return 1;
        if (p[i++]!=';' || m->count==MEDIA_PARAMS) return 0;
        size_t name = i = media_space(p,n,i);
        while (i<n && media_token(p[i])) i++;
        size_t width = i-name;
        i = media_space(p,n,i);
        if (i==n || p[i++]!='=') return 0;
        i = media_space(p,n,i);
        Part value;
        if (i<n && p[i]=='"') {
            size_t begin = ++i, out = i;
            while (i<n && p[i]!='"') {
                if (p[i]==92) {
                    i++;
                    if (i==n || (p[i]!='"' && p[i]!=92)) return 0;
                }
                p[out++] = p[i++];
            }
            if (i==n) return 0;
            i++;
            value = (Part){p+begin,out-begin};
        } else {
            size_t begin = i;
            while (i<n && media_token(p[i])) i++;
            if (i==begin) return 0;
            value = (Part){p+begin,i-begin};
        }
        if (!media_add(m,p+name,width,value)) return 0;
    }
}

static List media_parse(String *s, MEDIA_SITE) {
    Media m;
    List fields = {0};
    if (!media_read(&m,s)) return fields;
    for (size_t i=0; i<=2*m.count; i++) {
        Part part = !i ? m.type : i%2 ? m.params[i/2].name : m.params[i/2-1].value;
        String *item = build_string(&part,1,MEDIA_AT);
        List next = list_append(fields,&item,sizeof item,MEDIA_STRING);
        arc(item,0);
        arcList(fields,0);
        fields = next;
    }
    return fields;
}

static OptString media_format(List fields, MEDIA_SITE) {
    if (!(fields.length&1) || fields.length>2*MEDIA_PARAMS+1) return (OptString){0};
    String **items = (String **)fields.store->items;
    Media m;
    size_t used = items[0]->length;
    if (used>MEDIA_BYTES) return (OptString){0};
    memcpy(m.data,items[0]->bytes,used);
    if (!media_type(&m,used)) return (OptString){0};
    for (int64_t i=1; i<fields.length; i+=2) {
        size_t n = items[i]->length;
        if (n>MEDIA_BYTES-used || items[i+1]->length>MEDIA_BYTES) return (OptString){0};
        memcpy(m.data+used,items[i]->bytes,n);
        if (!media_add(&m,m.data+used,n,view(items[i+1]))) return (OptString){0};
        used += n;
    }
    char buf[MEDIA_BYTES];
    size_t n = m.type.length;
    memcpy(buf,m.data,n);
    for (size_t i=0; i<m.count; i++) {
        MediaParam a = m.params[i];
        buf[n++] = ';';
        buf[n++] = ' ';
        memcpy(buf+n,a.name.bytes,a.name.length);
        n += a.name.length;
        buf[n++] = '=';
        if (a.quote) buf[n++] = '"';
        for (size_t j=0; j<a.value.length; j++) {
            char c = a.value.bytes[j];
            if (c=='"' || c==92) buf[n++] = 92;
            buf[n++] = c;
        }
        if (a.quote) buf[n++] = '"';
    }
    Part result = {buf,n};
    return (OptString){1,build_string(&result,1,MEDIA_AT)};
}
