// One nonblocking exchange per slot. Handlers run on the calling thread.
#include <strings.h>
typedef struct {
    int fd;
    int64_t end, id;
    size_t used, sent;
    int responding, stop, unavailable;
    char data[65536+128];
} Exchange;

static Exchange *currentRequest;

static IoHandle ioHttpUnavailable(int64_t id) {
    if (!currentRequest || currentRequest->id != id) return (IoHandle){0,ioArgumentError};
    currentRequest->unavailable = 1;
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
    char byte;
    ssize_t n = recv(r->fd,&byte,1,MSG_PEEK);
    return (IoHandle){tcpNow() >= r->end || !n || (n < 0 && !tcpRetry()),{0}};
}

// Parse only a complete, bodyless GET. Never trust a client-supplied length.
static String *serverTarget(char *line) {
    if (strncmp(line,"GET /",5) || line[5] == '/') return NULL;
    char *path = line+4, *p = strchr(path,' ');
    if (!p || p-path > 4096 || strncmp(p," HTTP/1.1\r\n",11)) return NULL;
    for (char *q=path; q<p; q++)
        if (*q <= 32 || *q == '#' || *q == '\\') return NULL;
    Part target = {path,(size_t)(p-path)};
    int host = 0, length = 0;
    for (line=p+11; strcmp(line,"\r\n");) {
        char *end = strstr(line,"\r\n");
        if (!end) return NULL;
        *end = 0;
        char *value = strchr(line,':');
        if (!value || line == value) return NULL;
        *value++ = 0;
        if (strspn(line,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&'*+-.^_`|~") != strlen(line))
            return NULL;
        value += strspn(value," \t");
        if (strpbrk(value,"\r\n")) return NULL;
        if (!strcasecmp(line,"Host") && (host++ || !*value || strpbrk(value," \t,"))) return NULL;
        if (!strcasecmp(line,"Transfer-Encoding")) return NULL;
        if (!strcasecmp(line,"Content-Length") && (length++ || strcmp(value,"0"))) return NULL;
        line = end+2;
    }
    return host ? build_string(&target,1,0,0,0,0) : NULL;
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
    ssize_t n = recv(r->fd,r->data+r->used,8192-r->used,0);
    if (n <= 0) return n < 0 && tcpRetry() ? 0 : -1;
    size_t start = r->used;
    r->used += (size_t)n;
    for (size_t i=start; i<r->used; i++) {
        unsigned char c = r->data[i];
        if (c >= 127 || (c < 32 && c != '\r' && c != '\n' && c != '\t')) return -1;
    }
    r->data[r->used] = 0;
    char *end = strstr(r->data+(start > 3 ? start-3 : 0),"\r\n\r\n");
    if (!end) return r->used == 8192 ? -1 : 0;
    if (end+4 != r->data+r->used) return -1;
    String *path = serverTarget(r->data);
    if (!path) return -1;
    currentRequest = r;
    String *body = httpHandle(handler,path,r->id);
    currentRequest = NULL;
    arc(path,0);
    if (body->length > 65536 || tcpNow() >= r->end) {
        arc(body,0);
        return -1;
    }
    const char *status = r->unavailable ? "503 Service Unavailable" : "200 OK";
    int size = snprintf(r->data,128,"HTTP/1.1 %s\r\nContent-Length: %zu\r\nConnection: close\r\n\r\n",status,body->length);
    memcpy(r->data+size,body->bytes,body->length);
    r->used = (size_t)size+body->length;
    arc(body,0);
    r->responding = 1;
    return 0;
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
            slots[i] = (Exchange){.fd=fd,.id=++ioSerial,.end=tcpNow()+budget};
            ++active;
            if (!--limit) stop = 1;
        }
    }
    for (int i=0; i<capacity; i++) if (slots[i].fd >= 0) close(slots[i].fd);
    owner->listener = 1;
    owner->borrowed = 0;
    free(slots);
    return result;
}
