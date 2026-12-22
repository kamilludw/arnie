// One field per call. Spans borrow the input only until copied into the list.
enum { COOKIE_BYTES = 16384, COOKIE_PAIRS = 2048 };

static int cookie_digit(char c) { return c>='0' && c<='9'; }
static int cookie_alnum(char c) {
    return cookie_digit(c) || (c>='a' && c<='z') || (c>='A' && c<='Z');
}

static int cookie_is(Part part, const char *lower) {
    if (part.length!=strlen(lower)) return 0;
    for (size_t i=0; i<part.length; ++i) {
        char c = part.bytes[i];
        if (c>='A' && c<='Z') c += 'a'-'A';
        if (c!=lower[i]) return 0;
    }
    return 1;
}

static int cookie_domain(Part value) {
    const char *p = value.bytes;
    size_t first = p[0]=='.';
    if (value.length-first>253) return 0;
    for (size_t i=first; i<value.length; ++i) {
        if (p[i]=='.') {
            if (first==i || p[i-1]=='-') return 0;
            first = i+1;
        } else if (i-first>=63 || (!cookie_alnum(p[i]) && (p[i]!='-' || first==i))) return 0;
    }
    return first<value.length && p[value.length-1]!='-';
}

static int cookie_number(const char *p) {
    return 10*(p[0]-'0') + p[1]-'0';
}

static int cookie_expires(Part value) {
    const char *p = value.bytes;
    const char *shape = "Mon, 00 Jan 0000 00:00:00 GMT";
    if (value.length!=29) return 0;
    for (size_t i=3; i<29; ++i) {
        if (i>=8 && i<11) continue;
        if (shape[i]=='0' ? !cookie_digit(p[i]) : p[i]!=shape[i]) return 0;
    }
    int w=0, m=0;
    while (w<7 && memcmp(p,&"MonTueWedThuFriSatSun"[3*w],3)) ++w;
    while (m<12 && memcmp(p+8,&"JanFebMarAprMayJunJulAugSepOctNovDec"[3*m],3)) ++m;
    if (w==7 || m==12) return 0;
    int year = cookie_number(p+12)*100 + cookie_number(p+14);
    int leap = year%4==0 && (year%100!=0 || year%400==0);
    int days[] = {31,28+leap,31,30,31,30,31,31,30,31,30,31};
    int day = cookie_number(p+5);
    return year>=1601 && day>=1 && day<=days[m] && cookie_number(p+17)<24 &&
           cookie_number(p+20)<60 && cookie_number(p+23)<60;
}

static int cookie_attribute(Part name, int equal, Part value) {
    if (cookie_is(name,"secure") || cookie_is(name,"httponly") || cookie_is(name,"partitioned"))
        return !equal;
    if (!value.length) return 0;
    if (cookie_is(name,"expires")) return cookie_expires(value);
    if (cookie_is(name,"samesite"))
        return cookie_is(value,"lax") || cookie_is(value,"strict") || cookie_is(value,"none");
    if (cookie_is(name,"domain")) return cookie_domain(value);
    if (cookie_is(name,"path")) return !memchr(value.bytes,',',value.length);
    if (cookie_is(name,"max-age")) {
        size_t i = value.bytes[0]=='-';
        if (i==value.length) return 0;
        for (; i<value.length; ++i) if (!cookie_digit(value.bytes[i])) return 0;
        return 1;
    }
    return 0;
}

static int cookie_pair(Part name, int equal, Part *value) {
    if (!equal || !name.length) return 0;
    for (size_t i=0; i<name.length; ++i)
        if (!cookie_alnum(name.bytes[i]) && !strchr("!#$%&'*+-.^_|~`",name.bytes[i])) return 0;
    if (value->length>=2 && value->bytes[0]=='"' && value->bytes[value->length-1]=='"') {
        ++value->bytes;
        value->length -= 2;
    }
    for (size_t i=0; i<value->length; ++i) {
        char c = value->bytes[i];
        if (c==' ' || c=='"' || c==',' || c==92) return 0;
    }
    return 1;
}

static List cookie_parse(String *s, int response, int line, int column, size_t start, size_t end) {
    List fields = {0};
    const char *p = s->bytes;
    size_t n = s->length, i = 0;
    if (n>COOKIE_BYTES) return fields;
    for (size_t j=0; j<n; ++j) if (p[j]<32 || p[j]>126) return fields;
    while (fields.length<2*COOKIE_PAIRS) {
        while (i<n && p[i]==' ') ++i;
        size_t first = i;
        while (i<n && p[i]!=';') ++i;
        size_t last = i;
        while (last>first && p[last-1]==' ') --last;
        if (first==last) break;
        size_t sep = first;
        while (sep<last && p[sep]!='=') ++sep;
        size_t v = sep + (sep<last);
        Part name = {p+first,sep-first}, value = {p+v,last-v};
        if (response && fields.length) {
            if (!cookie_attribute(name,sep<last,value)) break;
        } else if (!cookie_pair(name,sep<last,&value)) break;
        for (int k=0; k<2; ++k) {
            String *item = build_string(k?&value:&name,1,line,column,start,end);
            List next = list_append(fields,&item,sizeof item,COOKIE_STRING);
            arc(item,0);
            arcList(fields,0);
            fields = next;
        }
        if (i==n) return fields;
        ++i;
    }
    arcList(fields,0);
    return (List){0};
}

static List cookie_request(String *s, int line, int column, size_t start, size_t end) {
    return cookie_parse(s,0,line,column,start,end);
}

static List cookie_response(String *s, int line, int column, size_t start, size_t end) {
    return cookie_parse(s,1,line,column,start,end);
}
