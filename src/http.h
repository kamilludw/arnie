// HTTP/1.1 GET on a caller-owned loopback connection. Once claimed,
// only a completely framed response permits a subsequent request.
#include <strings.h>
typedef struct Http {
    int fd, done, reusable, chunked, separator;
    int64_t end, left;
    size_t pos, used;
    char buffer[4096], location[8193];
    OptIoError error;
} Http;

static int httpWait(Http *h, short event, OptIoError error) {
    h->error = tcpNow() >= h->end ? ioTimeoutError : tcpWait(h->fd,event,h->end,error);
    if (!h->error.present && tcpNow() >= h->end) h->error = ioTimeoutError;
    if (!h->error.present) return 1;
    return 0;
}

static int httpFill(Http *h) {
    if (h->pos < h->used) return 1;
    while (httpWait(h,POLLIN,ioReadError)) {
        ssize_t n = recv(h->fd,h->buffer,sizeof h->buffer,0);
        if (n >= 0) {
            h->pos = 0;
            h->used = (size_t)n;
            return n != 0;
        }
        if (!tcpRetry()) { h->error = ioReadError; break; }
    }
    return 0;
}

// Count wire bytes, including CRLF. Reject embedded NULs and bare LF.
static int httpLine(Http *h, char *line, size_t *budget) {
    int cr = 0;
    while (*budget && httpFill(h)) {
        --*budget;
        unsigned char c = h->buffer[h->pos++];
        if (cr) { *line = 0; return c == '\n'; }
        if (c == '\r') cr = 1;
        else if ((c < 32 && c != '\t') || c >= 127) return 0;
        else *line++ = (char)c;
    }
    return 0;
}

static int64_t httpNumber(const char *p, int base) {
    if (!*p) return -1;
    int64_t value = 0;
    for (; *p; p++) {
        int digit = *p >= '0' && *p <= '9' ? *p-'0' :
                    *p >= 'A' && *p <= 'F' ? *p-'A'+10 :
                    *p >= 'a' && *p <= 'f' ? *p-'a'+10 : 16;
        if (digit >= base || value > (INT64_MAX-digit)/base) return -1;
        value = value*base + digit;
    }
    return value;
}

static int httpHeaders(Http *h) {
    char line[8193];
    size_t budget = 8192;
    if (!httpLine(h,line,&budget) || strncmp(line,"HTTP/1.1 ",9) ||
        strlen(line) < 13 || line[12] != ' ') return 0;
    line[12] = 0;
    int status = (int)httpNumber(line+9,10);
    if (status < 200 || status > 599) return 0;
    h->left = -1;
    h->reusable = 1;
    int location = 0;
    for (;;) {
        if (!httpLine(h,line,&budget)) return 0;
        if (!*line) break;
        char *value = strchr(line,':');
        if (!value || value == line) return 0;
        *value++ = 0;
        if (strspn(line,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&'*+-.^_`|~") != strlen(line)) return 0;
        value += strspn(value," \t");
        size_t n = strlen(value);
        while (n && (value[n-1] == ' ' || value[n-1] == '\t')) value[--n] = 0;
        if (!strcasecmp(line,"Content-Length")) {
            if (h->left >= 0 || h->chunked) return 0;
            h->left = httpNumber(value,10);
            if (h->left < 0) return 0;
        } else if (!strcasecmp(line,"Transfer-Encoding")) {
            if (h->left >= 0 || h->chunked || strcasecmp(value,"chunked")) return 0;
            h->chunked = 1;
        } else if (!strcasecmp(line,"Connection")) {
            if (strcasecmp(value,"keep-alive")) h->reusable = 0;
        } else if (!strcasecmp(line,"Location")) {
            if (location++) return 0;
            memcpy(h->location,value,n+1);
        }
    }
    if (status == 204 || status == 304) h->done = 1;
    else if (h->chunked) h->left = 0;
    else if (h->left < 0) h->reusable = 0;
    else if (!h->left) h->done = 1;
    return status;
}

static OptIoError httpFailure(Http *h) {
    if (!h->error.present) h->error = ioReadError;
    return h->error;
}

static IoHandle ioHttpGet(int64_t id, String *path, int64_t ms) {
    Stream *s = *ioFind(id);
    if (!s || s->fd < 0 || s->file || s->listener || ms < 0 || ms > INT32_MAX ||
        !path->length || path->length > 4096 || path->bytes[0] != '/' ||
        (path->length > 1 && path->bytes[1] == '/')) return (IoHandle){0,ioArgumentError};
    for (size_t i=0; i<path->length; i++) {
        unsigned char c = path->bytes[i];
        if (c <= 32 || c >= 127 || c == '#' || c == '\\') return (IoHandle){0,ioArgumentError};
    }
    Http *h = s->http;
    if (h && (!h->done || !h->reusable || h->error.present || h->pos != h->used))
        return (IoHandle){0,ioArgumentError};
    struct sockaddr_in peer;
    socklen_t size = sizeof peer;
    if (getpeername(s->fd,(struct sockaddr *)&peer,&size)) return (IoHandle){0,ioOpenError};
    if (!h) s->http = h = malloc(sizeof *h);
    if (!h) return (IoHandle){0,ioOpenError};
    *h = (Http){.fd=s->fd,.end=tcpNow()+ms*1000000};
    char request[4200];
    int n = snprintf(request,sizeof request,"GET %.*s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n\r\n",
                     (int)path->length,path->bytes,(int)ntohs(peer.sin_port));
    for (int i=0; i<n;) {
        if (!httpWait(h,POLLOUT,ioWriteError)) return (IoHandle){0,h->error};
        ssize_t sent = send(h->fd,request+i,(size_t)(n-i),MSG_NOSIGNAL);
        if (sent > 0) i += (int)sent;
        else if (!sent || !tcpRetry()) {
            h->error = ioWriteError;
            return (IoHandle){0,h->error};
        }
    }
    int status = httpHeaders(h);
    if (!status) return (IoHandle){0,httpFailure(h)};
    return (IoHandle){status,{0}};
}

static IoResult ioHttpLocation(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || !s->http || s->http->error.present) return (IoResult){&ioEmpty,ioArgumentError};
    Part p = text_part(s->http->location);
    return (IoResult){build_string(&p,1,0,0,0,0),{0}};
}

static int httpChunk(Http *h) {
    size_t budget = 128;
    char line[129];
    if (h->separator && (!httpLine(h,line,&budget) || *line)) return 0;
    if (!httpLine(h,line,&budget)) return 0;
    h->left = httpNumber(line,16);
    if (h->left < 0) return 0;
    h->separator = 1;
    if (!h->left) {
        if (!httpLine(h,line,&budget) || *line) return 0;
        h->done = 1;
    }
    return 1;
}

static IoResult ioHttpRead(int64_t id, int64_t count) {
    Stream *s = *ioFind(id);
    Http *h = s ? s->http : NULL;
    if (!h || h->error.present || count < 1 || count > 65536)
        return (IoResult){&ioEmpty,ioArgumentError};
    if (h->done) return (IoResult){&ioEmpty,{0}};
    if (tcpNow() >= h->end) {
        h->error = ioTimeoutError;
        return (IoResult){&ioEmpty,h->error};
    }
    if (h->chunked && !h->left && !httpChunk(h))
        return (IoResult){&ioEmpty,httpFailure(h)};
    if (h->done) return (IoResult){&ioEmpty,{0}};
    if (!httpFill(h)) {
        if (h->error.present || h->left >= 0) return (IoResult){&ioEmpty,httpFailure(h)};
        h->done = 1;
        return (IoResult){&ioEmpty,{0}};
    }
    if (h->left >= 0 && count > h->left) count = h->left;
    size_t n = h->used-h->pos;
    if (n > (size_t)count) n = (size_t)count;
    Part part = {h->buffer+h->pos,n};
    h->pos += n;
    if (h->left >= 0) {
        h->left -= (int64_t)n;
        if (!h->left && !h->chunked) h->done = 1;
    }
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}
