enum { MAIL_BYTES = 16384, MAIL_COUNT = 2048 };

static int mail_alnum(char c) {
    return (c>='A' && c<='Z') || (c>='a' && c<='z') || (c>='0' && c<='9');
}

static int mail_address(Part addr) {
    const char *p = addr.bytes;
    size_t n = addr.length, i = 0;
    if (!n || n>254) return 0;
    for (; i<n && p[i]!='@'; i++) {
        if (p[i]=='.') {
            if (!i || p[i-1]=='.') return 0;
        } else if (!mail_alnum(p[i]) && !(p[i] && strchr("!#$%&'*+-/=?^_`{}|~",p[i]))) return 0;
    }
    if (!i || i>64 || i==n || p[i-1]=='.') return 0;
    size_t label = ++i;
    for (; i<n; i++) {
        if (p[i]=='.') {
            if (i==label || p[i-1]=='-') return 0;
            label = i+1;
        } else if (i-label>=63 || (!mail_alnum(p[i]) && (p[i]!='-' || i==label))) return 0;
    }
    return i!=label && p[n-1]!='-';
}

// A null destination checks canonical size without rendering.
static int mail_add(char *dst, size_t *used, Part name, Part addr) {
    if (name.length>MAIL_BYTES || !mail_address(addr)) return 0;
    size_t n = *used + (*used ? 2 : 0) + addr.length + (name.length ? name.length+5 : 0);
    for (size_t i=0; i<name.length; i++) {
        char c = name.bytes[i];
        if (c<32 || c>126 || (c=='=' && i+1<name.length && name.bytes[i+1]=='?')) return 0;
        if (c=='"' || c==92) n++;
    }
    if (n>MAIL_BYTES) return 0;
    if (dst) {
        char *out = dst+*used;
        if (*used) { *out++ = ','; *out++ = ' '; }
        if (name.length) {
            *out++ = '"';
            for (size_t i=0; i<name.length; i++) {
                char c = name.bytes[i];
                if (c=='"' || c==92) *out++ = 92;
                *out++ = c;
            }
            *out++ = '"';
            *out++ = ' ';
            *out++ = '<';
        }
        memcpy(out,addr.bytes,addr.length);
        if (name.length) out[addr.length] = '>';
    }
    *used = n;
    return 1;
}

static List mail_parse(String *s, int line, int column, size_t start, size_t end) {
    List fields = {0};
    size_t n = s->length, i = 0, used = 0;
    if (n>MAIL_BYTES) return fields;
    char p[MAIL_BYTES];
    memcpy(p,s->bytes,n);
    for (;;) {
        while (i<n && p[i]==' ') i++;
        if (i==n || fields.length==2*MAIL_COUNT) break;
        size_t first = i;
        Part name = {p+i,0}, address;
        if (p[i]=='"') {
            size_t out = ++i;
            while (i<n && p[i]!='"') {
                if (p[i]==92) {
                    i++;
                    if (i==n || (p[i]!='"' && p[i]!=92)) goto invalid;
                }
                p[out++] = p[i++];
            }
            if (i==n || out==first+1) break;
            name = (Part){p+first+1,out-first-1};
            i++;
            while (i<n && p[i]==' ') i++;
            if (i==n || p[i]!='<') break;
        } else {
            while (i<n && p[i]!='<' && p[i]!=',') i++;
        }
        if (i<n && p[i]=='<') {
            if (!name.length) {
                size_t last = i;
                while (last>first && p[last-1]==' ') last--;
                for (size_t j=first; j<last; j++)
                    if (!mail_alnum(p[j]) && p[j]!=' ' && p[j]!='-' && p[j]!=39) goto invalid;
                name.length = last-first;
            }
            first = ++i;
            while (i<n && p[i]!='>') i++;
            if (i==n) break;
            address = (Part){p+first,i-first};
            i++;
            while (i<n && p[i]==' ') i++;
        } else {
            size_t last = i;
            while (last>first && p[last-1]==' ') last--;
            address = (Part){p+first,last-first};
        }
        if (!mail_add(NULL,&used,name,address)) break;
        for (int k=0; k<2; k++) {
            String *item = build_string(k?&address:&name,1,line,column,start,end);
            List next = list_append(fields,&item,sizeof item,MAIL_STRING);
            arc(item,0);
            arcList(fields,0);
            fields = next;
        }
        if (i==n) return fields;
        if (p[i++]!=',') break;
    }
invalid:
    arcList(fields,0);
    return (List){0};
}

static OptString mail_format(List fields, int line, int column, size_t start, size_t end) {
    if (!fields.length || fields.length%2 || fields.length>2*MAIL_COUNT) return (OptString){0};
    String **items = (String **)fields.store->items;
    char buf[MAIL_BYTES];
    size_t used = 0;
    for (int64_t i=0; i<fields.length; i+=2)
        if (!mail_add(buf,&used,view(items[i]),view(items[i+1]))) return (OptString){0};
    Part out = {buf,used};
    return (OptString){1,build_string(&out,1,line,column,start,end)};
}
