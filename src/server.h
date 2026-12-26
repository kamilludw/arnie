// One nonblocking exchange per slot. Handlers run on the calling thread.
#include <strings.h>
typedef struct {
    int fd;
    int64_t end, id;
    size_t used, sent;
    int responding, stop, status, cancelled;
    size_t headers, length, extra;
    char *target, *fields;
    char response[8064];
    char data[8192+65536];
} Exchange;

static Exchange *currentRequest;

static IoHandle ioHttpUnavailable(int64_t id) {
    if (!currentRequest || currentRequest->id != id) return (IoHandle){0,ioArgumentError};
    currentRequest->status = 503;
    return (IoHandle){503,{0}};
}

static IoHandle ioHttpStop(int64_t id) {
    if (!currentRequest || currentRequest->id != id) return (IoHandle){0,ioArgumentError};
    currentRequest->stop = 1;
    return (IoHandle){1,{0}};
}

static IoHandle ioHttpCancelled(int64_t id) {
    Exchange *r = currentRequest;
    if (!r || r->id != id) return (IoHandle){0,ioArgumentError};
    if (r->fd < 0) return (IoHandle){r->cancelled,{0}};
    char byte;
    ssize_t n = recv(r->fd,&byte,1,MSG_PEEK);
    return (IoHandle){tcpNow() >= r->end || !n || (n < 0 && !tcpRetry()),{0}};
}

static const char serverToken[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&'*+-.^_`|~";

static int serverName(String *name) {
    return name->length && name->length <= 8192 && strspn(name->bytes,serverToken) == name->length;
}

static IoResult serverCopy(char *data, size_t length) {
    Part part = {data,length};
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}

static IoResult ioHttpMethod(int64_t id) {
    Exchange *r = currentRequest;
    if (!r || r->id != id) return (IoResult){&ioEmpty,ioArgumentError};
    return serverCopy(r->data,strlen(r->data));
}

static IoResult ioHttpBody(int64_t id) {
    Exchange *r = currentRequest;
    if (!r || r->id != id) return (IoResult){&ioEmpty,ioArgumentError};
    return serverCopy(r->data+r->headers,r->length);
}

// Advance past each parsed field. NULL marks exhaustion, even empty matches own a string.
static String *serverNextHeader(char **cursor, String *name) {
    while (**cursor != '\r') {
        char *field = *cursor, *raw = field+strlen(field)+1;
        *cursor = raw+strlen(raw)+2;
        if (!strcasecmp(name->bytes,field)) {
            char *value = raw+strspn(raw," \t");
            size_t n = strlen(value);
            while (n && (value[n-1]==' ' || value[n-1]=='\t')) n--;
            return serverCopy(value,n).r0;
        }
    }
    return NULL;
}

static IoResult ioHttpHeader(int64_t id, String *name) {
    Exchange *r = currentRequest;
    if (!r || r->id != id || !serverName(name)) return (IoResult){&ioEmpty,ioArgumentError};
    char *cursor = r->fields;
    String *value = serverNextHeader(&cursor,name);
    return (IoResult){value ? value : &ioEmpty,{0}};
}

#ifdef ARNIE_HTTP_HEADER_VALUES
static IoNames ioHttpHeaderValues(int64_t id, String *name) {
    Exchange *r = currentRequest;
    if (!r || r->id != id || !serverName(name)) return (IoNames){{0},ioArgumentError};
    IoNames values = {0};
    char *cursor = r->fields;
    String *value;
    while ((value = serverNextHeader(&cursor,name))) {
        List next = list_append(values.r0,&value,sizeof value,IO_STRING);
        arc(value,0);
        arcList(values.r0,0);
        values.r0 = next;
    }
    return values;
}
#endif

static IoHandle ioHttpStatus(int64_t id, int64_t status) {
    if (!currentRequest || currentRequest->id != id || status < 200 || status > 599)
        return (IoHandle){0,ioArgumentError};
    currentRequest->status = (int)status;
    return (IoHandle){status,{0}};
}

static IoHandle ioHttpAddHeader(int64_t id, String *name, String *value) {
    Exchange *r = currentRequest;
    if (!r || r->id != id || !serverName(name) || value->length > 8192 ||
        name->length+value->length+4 > sizeof r->response-r->extra ||
        !strcasecmp(name->bytes,"Content-Length") || !strcasecmp(name->bytes,"Transfer-Encoding") ||
        !strcasecmp(name->bytes,"Connection") || !strcasecmp(name->bytes,"Trailer") ||
        !strcasecmp(name->bytes,"Upgrade")) return (IoHandle){0,ioArgumentError};
    for (size_t i=0; i<value->length; i++) {
        unsigned char c = value->bytes[i];
        if ((c < 32 && c != '\t') || c >= 127) return (IoHandle){0,ioArgumentError};
    }
    char *p = r->response+r->extra;
    memcpy(p,name->bytes,name->length);
    memcpy(p+name->length,": ",2);
    memcpy(p+name->length+2,value->bytes,value->length);
    memcpy(p+name->length+2+value->length,"\r\n",2);
    r->extra += name->length+value->length+4;
    return (IoHandle){1,{0}};
}

// Split the complete ASCII prefix in place. The body can contain any byte.
static int serverParse(Exchange *r) {
    char *method = r->data, *path = strchr(method,' ');
    if (!path) return 0;
    *path++ = 0;
    if (strcmp(method,"GET") && strcmp(method,"HEAD") && strcmp(method,"POST") &&
        strcmp(method,"PUT") && strcmp(method,"PATCH") && strcmp(method,"DELETE") &&
        strcmp(method,"OPTIONS")) return 0;
    char *p = strchr(path,' ');
    if (*path != '/' || path[1] == '/' || !p || p-path > 4096 || strncmp(p," HTTP/1.1\r\n",11)) return 0;
    for (char *q=path; q<p; q++)
        if (*q <= 32 || *q == '#' || *q == '\\') return 0;
    *p = 0;
    r->target = path;
    r->fields = p+11;
    int host = 0, length = 0;
    for (char *line=r->fields; line != r->data+r->headers-2;) {
        char *end = strstr(line,"\r\n");
        if (!end) return 0;
        *end = 0;
        char *value = strchr(line,':');
        if (!value || line == value) return 0;
        *value++ = 0;
        if (strspn(line,serverToken) != strlen(line)) return 0;
        value += strspn(value," \t");
        if (strpbrk(value,"\r\n")) return 0;
        if (!strcasecmp(line,"Host") && (host++ || !*value || strpbrk(value," \t,"))) return 0;
        if (!strcasecmp(line,"Transfer-Encoding")) return 0;
        if (!strcasecmp(line,"Content-Length")) {
            if (length++ || !*value) return 0;
            for (; *value; value++) {
                if (*value < '0' || *value > '9') return 0;
                r->length = r->length*10+(size_t)(*value-'0');
                if (r->length > 65536) return 0;
            }
        }
        line = end+2;
    }
    return host && (!r->length || (strcmp(method,"GET") && strcmp(method,"HEAD")));
}

// Both transports feed newly buffered bytes through the same framing and dispatch.
static int serverDispatch(Exchange *r, size_t start, HttpHandler handler) {
    if (!r->headers) {
        for (size_t i=start; i<r->used && i<8192; i++) {
            unsigned char c = r->data[i];
            if (c >= 127 || (c < 32 && c != '\r' && c != '\n' && c != '\t')) return -1;
            if (i >= 3 && !memcmp(r->data+i-3,"\r\n\r\n",4)) {
                r->headers = i+1;
                r->data[r->headers-1] = 0;
                if (!serverParse(r)) return -1;
                break;
            }
        }
        if (!r->headers) return r->used >= 8192 ? -1 : 0;
    }
    if (r->used > r->headers+r->length) return -1;
    if (r->used < r->headers+r->length) return 0;
    int head = !strcmp(r->data,"HEAD");
    Part target = text_part(r->target);
    String *path = build_string(&target,1,0,0,0,0);
    currentRequest = r;
    String *body = httpHandle(handler,path,r->id);
    currentRequest = NULL;
    arc(path,0);
    if (!body) return -1;
    if (body->length > 65536 || (r->fd >= 0 && tcpNow() >= r->end)) {
        arc(body,0);
        return -1;
    }
    int code = r->status ? r->status : 200;
    const char *reason = code == 200 ? "OK" : code == 503 ? "Service Unavailable" : "";
    int size = snprintf(r->data,128,"HTTP/1.1 %d %s\r\nConnection: close\r\n",code,reason);
    size_t length = code == 205 ? 0 : body->length;
    if (code == 204 || code == 304) length = 0;
    else size += snprintf(r->data+size,128-size,"Content-Length: %zu\r\n",length);
    memcpy(r->data+size,r->response,r->extra);
    r->used = (size_t)size+r->extra;
    memcpy(r->data+r->used,"\r\n",2);
    r->used += 2;
    if (!head && length) {
        memcpy(r->data+r->used,body->bytes,length);
        r->used += length;
    }
    arc(body,0);
    r->responding = 1;
    return 0;
}

static IoResult ioHttpTest(String *request, int cancelled, HttpHandler handler) {
    if (currentRequest || request->length > sizeof(((Exchange *)0)->data))
        return (IoResult){&ioEmpty,ioArgumentError};
    if (ioSerial == INT64_MAX) return (IoResult){&ioEmpty,ioOpenError};
    Exchange *r = calloc(1,sizeof *r);
    if (!r) return (IoResult){&ioEmpty,ioOpenError};
    r->fd = -1;
    r->cancelled = cancelled;
    r->id = ioNewId();
    r->used = request->length;
    memcpy(r->data,request->bytes,r->used);
    serverDispatch(r,0,handler);
    IoResult result = r->responding ? serverCopy(r->data,r->used) :
                                     (IoResult){&ioEmpty,ioArgumentError};
    free(r);
    return result;
}

// 0 keeps the slot, 1 completes it, -1 cancels this exchange only.
static int serverStep(Exchange *r, HttpHandler handler) {
    if (tcpNow() >= r->end) return -1;
    if (r->responding) {
        ssize_t n = send(r->fd,r->data+r->sent,r->used-r->sent,MSG_NOSIGNAL);
        if (n <= 0) return n < 0 && tcpRetry() ? 0 : -1;
        r->sent += (size_t)n;
        return r->sent == r->used;
    }
    size_t maximum = r->headers ? r->headers+r->length : 8192;
    ssize_t n = recv(r->fd,r->data+r->used,maximum-r->used,0);
    if (n <= 0) return n < 0 && tcpRetry() ? 0 : -1;
    size_t start = r->used;
    r->used += (size_t)n;
    return serverDispatch(r,start,handler);
}

static IoHandle ioHttpServe(int64_t id, int64_t capacity, int64_t limit, int64_t ms, HttpHandler handler) {
    int listener = tcpFd(id,1);
    if (listener < 0 || currentRequest || capacity < 1 || capacity > 32 ||
        limit < 1 || ms < 1 || ms > INT32_MAX) return (IoHandle){0,ioArgumentError};
    Exchange *slots = calloc((size_t)capacity,sizeof *slots);
    if (!slots) return (IoHandle){0,ioOpenError};
    Stream *owner = *ioFind(id);
    owner->borrowed = 1;
    owner->listener = 2; // suppress concurrent raw accepts in a handler
    for (int i=0; i<capacity; i++) slots[i].fd = -1;
    IoHandle result = {0};
    int active = 0, stop = 0;
    int64_t budget = ms*1000000;
    while (!stop || active) {
        struct pollfd fds[33];
        fds[0] = (struct pollfd){!stop && active < capacity ? listener : -1,POLLIN,0};
        int64_t now = tcpNow(), end = now+budget;
        for (int i=0; i<capacity; i++) {
            Exchange *r = slots+i;
            fds[i+1] = (struct pollfd){r->fd,r->responding ? POLLOUT : POLLIN,0};
            if (r->fd >= 0 && r->end < end) end = r->end;
        }
        if (poll(fds,(nfds_t)capacity+1,end > now ? (int)((end-now+999999)/1000000) : 0) < 0) {
            if (errno == EINTR) continue;
            result.r1 = ioReadError;
            break;
        }
        if (!active && !fds[0].revents) { result.r1 = ioTimeoutError; break; }
        for (int i=0; i<capacity; i++) {
            Exchange *r = slots+i;
            if (r->fd < 0 || (!fds[i+1].revents && tcpNow() < r->end)) continue;
            int status = serverStep(r,handler);
#ifdef ARNIE_EXITING
            if (ARNIE_EXITING) goto finish;
#endif
            if (r->stop) stop = 1;
            if (status) {
                if (status > 0) ++result.r0;
                close(r->fd);
                r->fd = -1;
                --active;
            }
        }
        if (!stop && fds[0].revents) {
            int fd = accept(listener,NULL,NULL);
            if (fd < 0 && tcpRetry()) continue;
            if (!tcpPrepare(fd) || ioSerial == INT64_MAX) {
                if (fd >= 0) close(fd);
                result.r1 = ioOpenError;
                stop = 1;
                continue;
            }
            int i = 0;
            while (slots[i].fd >= 0) ++i;
            slots[i] = (Exchange){.fd=fd,.id=ioNewId(),.end=tcpNow()+budget};
            ++active;
            if (!--limit) stop = 1;
        }
    }
#ifdef ARNIE_EXITING
finish:
#endif
    for (int i=0; i<capacity; i++) if (slots[i].fd >= 0) close(slots[i].fd);
    owner->listener = 1;
    owner->borrowed = 0;
    free(slots);
    return result;
}
