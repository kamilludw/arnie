// Borrowed components include delimiters, preserving explicitly empty fields.
enum { URL_SCHEME, URL_AUTH, URL_PATH, URL_QUERY, URL_FRAGMENT, URL_COUNT };
typedef struct { Part field[URL_COUNT]; } Url;
#define URL_SITE int line, int column, size_t start, size_t end
#define URL_AT line,column,start,end

static int url_letter(int c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z');
}

static int url_digit(int c) { return c >= '0' && c <= '9'; }

static int url_hex(int c) {
    if (url_digit(c)) return c-'0';
    if (c >= 'A' && c <= 'F') return c-'A'+10;
    if (c >= 'a' && c <= 'f') return c-'a'+10;
    return -1;
}

static int url_plain(int c) {
    return url_letter(c) || url_digit(c) || (c && strchr("-._~",c));
}

static String *query_encode(String *s, URL_SITE) {
    static const char hex[] = "0123456789ABCDEF";
    if (s->length > SIZE_MAX/3) abort();
    char *buf = malloc(s->length ? 3*s->length : 1);
    if (!buf) abort();
    size_t n = 0;
    for (size_t i=0; i<s->length; ++i) {
        unsigned char c = s->bytes[i];
        if (url_plain(c)) buf[n++] = c;
        else {
            buf[n++] = '%';
            buf[n++] = hex[c>>4];
            buf[n++] = hex[c&15];
        }
    }
    Part out = {buf,n};
    String *result = build_string(&out,1,URL_AT);
    free(buf);
    return result;
}

static OptString query_decode(String *s, URL_SITE) {
    char *buf = malloc(s->length ? s->length : 1);
    if (!buf) abort();
    size_t n = 0;
    String *result = NULL;
    for (size_t i=0; i<s->length; ++i) {
        char c = s->bytes[i];
        if (c == '%') {
            if (s->length-i < 3) goto done;
            int hi = url_hex(s->bytes[++i]), lo = url_hex(s->bytes[++i]);
            if (hi < 0 || lo < 0) goto done;
            c = (char)(hi*16+lo);
        }
        buf[n++] = c;
    }
    if (utf8_length((const unsigned char *)buf,n) >= 0) {
        Part out = {buf,n};
        result = build_string(&out,1,URL_AT);
    }
done:
    free(buf);
    return (OptString){result != NULL,result};
}

// Check the authority envelope only. Do not resolve names or interpret addresses.
static int url_authority(const char *p, size_t n) {
    size_t host = 0;
    for (size_t i=0; i<n; ++i) {
        if (p[i] != '@') continue;
        if (host || memchr(p,'[',i) || memchr(p,']',i)) return 0;
        host = i+1;
    }
    size_t i = host;
    if (i<n && p[i]=='[') {
        ++i;
        while (i<n && p[i]!=']' && p[i]!='[') ++i;
        if (i==host+1 || i==n || p[i++]!=']') return 0;
    } else {
        while (i<n && p[i]!=':') {
            if (p[i]=='[' || p[i]==']') return 0;
            ++i;
        }
    }
    if (i<n && p[i++]!=':') return 0;
    while (i<n) if (!url_digit(p[i++])) return 0;
    return 1;
}

static int url_read(String *s, Url *u) {
    const char *p = s->bytes;
    size_t n = s->length, i = 0;
    for (int k=0; k<URL_COUNT; ++k) u->field[k] = (Part){"",0};
    for (size_t j=0; j<n; ++j) {
        unsigned char c = p[j];
        if (c=='%') {
            if (n-j<3 || url_hex(p[j+1])<0 || url_hex(p[j+2])<0) return 0;
            j += 2;
        } else if (!c || (!url_plain(c) && !strchr(":/?#[]@!$&'()*+,;=",c))) return 0;
    }
    while (i<n && !strchr(":/?#",p[i])) ++i;
    if (i<n && p[i]==':') {
        if (!i || !url_letter(p[0])) return 0;
        for (size_t j=1; j<i; ++j)
            if (!url_letter(p[j]) && !url_digit(p[j]) && !strchr("+.-",p[j])) return 0;
        u->field[URL_SCHEME] = (Part){p,++i};
    } else i = 0;
    if (n-i>=2 && p[i]=='/' && p[i+1]=='/') {
        size_t begin = i;
        i += 2;
        while (i<n && !strchr("/?#",p[i])) ++i;
        if (!url_authority(p+begin+2,i-begin-2)) return 0;
        u->field[URL_AUTH] = (Part){p+begin,i-begin};
    }
    for (size_t j=i; j<n; ++j) if (p[j]=='[' || p[j]==']') return 0;
    size_t begin = i;
    while (i<n && p[i]!='?' && p[i]!='#') ++i;
    u->field[URL_PATH] = (Part){p+begin,i-begin};
    if (i<n && p[i]=='?') {
        begin = i;
        while (i<n && p[i]!='#') ++i;
        u->field[URL_QUERY] = (Part){p+begin,i-begin};
    }
    if (i<n && memchr(p+i+1,'#',n-i-1)) return 0;
    u->field[URL_FRAGMENT] = (Part){p+i,n-i};
    return 1;
}

static List url_parse(String *s, URL_SITE) {
    Url u;
    List list = {0};
    if (!url_read(s,&u)) return list;
    for (int k=0; k<URL_COUNT; ++k) {
        String *v = build_string(&u.field[k],1,URL_AT);
        List next = list_append(list,&v,sizeof v,URL_STRING);
        arc(v,0);
        arcList(list,0);
        list = next;
    }
    return list;
}

// RFC 3986 section 5.2.4, in place. Only literal dot segments are special.
static size_t url_clean(char *p, size_t n) {
    size_t i = 0, out = 0;
    while (i<n) {
        size_t from = i;
        int slash = p[i]=='/';
        i += slash;
        size_t begin = i;
        while (i<n && p[i]!='/') ++i;
        size_t len = i-begin;
        if ((len==1 || (len==2 && p[begin+1]=='.')) && p[begin]=='.') {
            if (!slash) {
                if (i<n) ++i;
                continue;
            }
            if (len==2) {
                while (out && p[out-1]!='/') --out;
                if (out) --out;
            }
            if (i==n) p[out++] = '/';
        } else {
            memmove(p+out,p+from,i-from);
            out += i-from;
        }
    }
    return out;
}

static OptString url_resolve(String *base, String *ref, URL_SITE) {
    Url b, r;
    if (!url_read(base,&b) || !b.field[URL_SCHEME].length || !url_read(ref,&r))
        return (OptString){0};
    Part prefix = {"",0}, path = r.field[URL_PATH];
    int clean = 1;
    if (!r.field[URL_SCHEME].length) {
        r.field[URL_SCHEME] = b.field[URL_SCHEME];
        if (!r.field[URL_AUTH].length) {
            r.field[URL_AUTH] = b.field[URL_AUTH];
            if (!path.length) {
                clean = 0;
                r.field[URL_PATH] = b.field[URL_PATH];
                if (!r.field[URL_QUERY].length) r.field[URL_QUERY] = b.field[URL_QUERY];
            } else if (path.bytes[0]!='/') {
                prefix = b.field[URL_PATH];
                if (!prefix.length && b.field[URL_AUTH].length) prefix = (Part){"/",1};
                while (prefix.length && prefix.bytes[prefix.length-1]!='/') --prefix.length;
            }
        }
    }
    char *buf = NULL;
    if (clean && path.length) {
        if (prefix.length > SIZE_MAX-path.length) abort();
        size_t n = prefix.length+path.length;
        buf = malloc(n);
        if (!buf) abort();
        memcpy(buf,prefix.bytes,prefix.length);
        memcpy(buf+prefix.length,path.bytes,path.length);
        r.field[URL_PATH] = (Part){buf,url_clean(buf,n)};
    }
    String *result = build_string(r.field,URL_COUNT,URL_AT);
    free(buf);
    return (OptString){1,result};
}
#undef URL_SITE
#undef URL_AT
