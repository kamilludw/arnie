// Addresses use network byte order. A prefix appends its bit count.
#include <arpa/inet.h>
#define IP_SITE int line, int column, size_t start, size_t end

static OptBytes ip_parse(String *s, int prefix, IP_SITE) {
    if (!s->length || s->length > 49) return (OptBytes){0};
    const char *p = s->bytes;
    size_t n = 0;
    int v6 = 0, digits = 0;
    while (n < s->length && p[n] != '/') {
        if (p[n] == ':') v6 = 1;
        else if (p[n] != '.' && !(p[n] >= '0' && p[n] <= '9') &&
                 !(p[n] >= 'a' && p[n] <= 'f') && !(p[n] >= 'A' && p[n] <= 'F'))
            return (OptBytes){0};
        // Darwin inet_pton accepts extra leading zeros in IPv6 groups.
        if (p[n] == ':' || p[n] == '.') digits = 0;
        else if (++digits > 4) return (OptBytes){0};
        n++;
    }
    if (!n || n > 45 || (n < s->length) != prefix) return (OptBytes){0};
    char text[46];
    memcpy(text,p,n);
    text[n] = 0;
    // Some hosts accept leading zeroes in dotted octets.
    if (strchr(text,'.')) {
        const char *tail = strrchr(text,':');
        tail = tail ? tail+1 : text;
        for (;;) {
            if (*tail == '0' && tail[1] >= '0' && tail[1] <= '9') return (OptBytes){0};
            tail = strchr(tail,'.');
            if (!tail) break;
            tail++;
        }
    }
    unsigned char data[17];
    size_t size = v6 ? 16 : 4;
    if (inet_pton(v6 ? AF_INET6 : AF_INET,text,data) != 1) return (OptBytes){0};
    if (prefix) {
        size_t i = n+1;
        if (i == s->length || (p[i] == '0' && i+1 < s->length)) return (OptBytes){0};
        unsigned bits = 0;
        for (; i < s->length; i++) {
            if (p[i] < '0' || p[i] > '9') return (OptBytes){0};
            bits = bits*10 + (p[i]-'0');
            if (bits > size*8) return (OptBytes){0};
        }
        data[size++] = (unsigned char)bits;
    }
    Part part = {(const char *)data,size};
    return (OptBytes){1,build_string(&part,1,line,column,start,end)};
}

static int ip_valid(String *s, size_t prefix) {
    return (s->length == 4+prefix || s->length == 16+prefix) &&
           (!prefix || (unsigned char)s->bytes[s->length-1] <= (s->length-1)*8);
}

static OptBool ip_contains(String *net, String *ip) {
    if (!ip_valid(net,1) || !ip_valid(ip,0)) return (OptBool){0};
    if (net->length != ip->length+1) return (OptBool){1,0};
    unsigned bits = (unsigned char)net->bytes[ip->length];
    unsigned n = bits/8, rem = bits%8;
    if (memcmp(net->bytes,ip->bytes,n)) return (OptBool){1,0};
    return (OptBool){1,!rem || !((net->bytes[n]^ip->bytes[n]) & ((255 << (8-rem)) & 255))};
}

static OptString ip_format(String *s, size_t prefix, IP_SITE) {
    if (!ip_valid(s,prefix)) return (OptString){0};
    const unsigned char *p = (const unsigned char *)s->bytes;
    size_t size = s->length-prefix;
    char text[50];
    int n = 0;
    static const unsigned char mapped[12] = {[10]=255,[11]=255};
    if (size == 4 || !memcmp(p,mapped,12)) {
        const unsigned char *v = p+size-4;
        n = snprintf(text,sizeof text,"%s%u.%u.%u.%u",size == 4 ? "" : "::ffff:",v[0],v[1],v[2],v[3]);
    } else {
        // Compress the first longest run of at least two zero groups.
        unsigned group[8];
        int best = -1, length = 1, run = 0;
        for (int i=0; i<8; i++) {
            group[i] = p[2*i]*256 + p[2*i+1];
            run = group[i] ? 0 : run+1;
            if (run > length) { best = i+1-run; length = run; }
        }
        for (int i=0; i<8;) {
            if (i == best) {
                text[n++] = ':';
                text[n++] = ':';
                i += length;
            } else {
                if (n && text[n-1] != ':') text[n++] = ':';
                n += snprintf(text+n,sizeof text-n,"%x",group[i++]);
            }
        }
    }
    if (prefix) n += snprintf(text+n,sizeof text-n,"/%u",p[size]);
    Part part = {text,(size_t)n};
    return (OptString){1,build_string(&part,1,line,column,start,end)};
}

#define parse_ip(s,...) ip_parse(s,0,__VA_ARGS__)
#define parse_cidr(s,...) ip_parse(s,1,__VA_ARGS__)
#define format_ip(s,...) ip_format(s,0,__VA_ARGS__)
#define format_cidr(s,...) ip_format(s,1,__VA_ARGS__)
#undef IP_SITE
