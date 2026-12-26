// One nonblocking exchange per slot. The poll thread owns sockets and admission.
#include <strings.h>
typedef struct {
    int fd;
    int64_t end, id;
    size_t used, sent;
    int responding, automatic, stop, status, cancelled;
    size_t headers, length, extra;
    char *target, *fields;
    char response[8064];
    size_t requestLimit, responseLimit;
    char *data;
} Exchange;

static _Thread_local Exchange *currentRequest;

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
                // Keep checking syntax after crossing the limit without overflowing.
                if (r->length <= r->requestLimit) r->length = r->length*10+(size_t)(*value-'0');
            }
        }
        line = end+2;
    }
    return host && (!r->length || (strcmp(method,"GET") && strcmp(method,"HEAD")));
}

// Only a live socket can queue an automatic reply. Never copy staged handler fields.
static int serverError(Exchange *r, const char *status) {
    if (r->fd < 0 || tcpNow() >= r->end) return -1;
    r->used = (size_t)snprintf(r->data,128,
        "HTTP/1.1 %s\r\nConnection: close\r\nContent-Length: 0\r\n\r\n",status);
    r->responding = r->automatic = 1;
    return 0;
}

static int serverReply(Exchange *r, HttpHandler handler) {
    int head = !strcmp(r->data,"HEAD");
    Part target = text_part(r->target);
    String *path = build_string(&target,1,0,0,0,0);
    currentRequest = r;
#ifdef ARNIE_HANDLER
    int savedStatus = ioExit;
    handling = r->fd >= 0; // The recorder retains ordinary trap semantics.
#endif
    String *body = httpHandle(handler,path,r->id);
    currentRequest = NULL;
    arc(path,0);
#ifdef ARNIE_HANDLER
    handling = 0;
    if (handlerFailed) {
        handlerFailed = 0;
        ioExit = savedStatus;
        r->stop = 0;
        return serverError(r,"500 Internal Server Error");
    }
#endif
    if (!body || body->length > r->responseLimit) {
        if (body) arc(body,0);
        return serverError(r,"500 Internal Server Error");
    }
    if (r->fd >= 0 && tcpNow() >= r->end) {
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

// Both transports feed newly buffered bytes through the same framing and dispatch.
static int serverDispatch(Exchange *r, size_t start, HttpHandler handler, int parallel) {
    if (!r->headers) {
        for (size_t i=start; i<r->used && i<8192; i++) {
            unsigned char c = r->data[i];
            if (c >= 127 || (c < 32 && c != '\r' && c != '\n' && c != '\t')) return serverError(r,"400 Bad Request");
            if (i >= 3 && !memcmp(r->data+i-3,"\r\n\r\n",4)) {
                r->headers = i+1;
                r->data[r->headers-1] = 0;
                if (!serverParse(r)) return serverError(r,"400 Bad Request");
                break;
            }
        }
        if (!r->headers) return r->used >= 8192 ? serverError(r,"400 Bad Request") : 0;
    }
    if (r->length > r->requestLimit) return serverError(r,"413 Content Too Large");
    if (r->used > r->headers+r->length) return serverError(r,"400 Bad Request");
    if (r->used < r->headers+r->length) return 0;
    return parallel ? 2 : serverReply(r,handler);
}

// One buffer per slot, reused for the response. Zero denotes invalid limits.
static size_t serverBuffer(int64_t input, int64_t output) {
    if (input < 0 || output < 0 || input > 1048576 || output > 1048576) return 0;
    return 8192+(size_t)(input > output ? input : output);
}

static IoResult ioHttpTestLimited(String *request, int cancelled, int64_t input, int64_t output, HttpHandler handler) {
    size_t buffer = serverBuffer(input,output);
    if (currentRequest || !buffer || request->length > 8192+(size_t)input)
        return (IoResult){&ioEmpty,ioArgumentError};
    if (ioSerial == INT64_MAX) return (IoResult){&ioEmpty,ioOpenError};
    Exchange *r = calloc(1,sizeof *r+buffer);
    if (!r) return (IoResult){&ioEmpty,ioOpenError};
    r->fd = -1;
    r->data = (char *)(r+1);
    r->requestLimit = (size_t)input;
    r->responseLimit = (size_t)output;
    r->cancelled = cancelled;
    r->id = ioNewId();
    r->used = request->length;
    memcpy(r->data,request->bytes,r->used);
    serverDispatch(r,0,handler,0);
    IoResult result = r->responding ? serverCopy(r->data,r->used) :
                                     (IoResult){&ioEmpty,ioArgumentError};
    free(r);
    return result;
}

static IoResult ioHttpTest(String *request, int cancelled, HttpHandler handler) {
    return ioHttpTestLimited(request,cancelled,65536,65536,handler);
}

// 0 keeps the slot, 1 completes it, 2 hands it to a worker, -1 cancels this exchange only.
static int serverStep(Exchange *r, HttpHandler handler, int parallel) {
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
    return serverDispatch(r,start,handler,parallel);
}

#ifdef ARNIE_HTTP_THREADS
// While running, only this worker may touch its exchange. One byte per
// occupied slot fits in the shared pipe even during an early shutdown.
typedef struct {
    pthread_t thread;
    Exchange *slot;
    HttpHandler handler;
    int notify, running, result, code;
    unsigned char index;
#ifdef ARNIE_HTTP_TESTING
    int line, col;
    size_t first, last;
#endif
} ServerWorker;

static void *serverWork(void *arg) {
    ServerWorker *w = arg;
    w->result = serverReply(w->slot,w->handler);
    w->code = programExit;
#ifdef ARNIE_HTTP_TESTING
    w->line = exitLine;
    w->col = column;
    w->first = start;
    w->last = end;
#endif
    while (write(w->notify,&w->index,1) < 0) if (errno != EINTR) abort();
    return NULL;
}

static int serverJoin(ServerWorker *w) {
    if (pthread_join(w->thread,NULL)) abort();
    w->running = 0;
    if (w->code >= 0 && programExit < 0) {
        programExit = w->code;
#ifdef ARNIE_HTTP_TESTING
        exitLine = w->line;
        location(w->col,w->first,w->last);
#endif
    }
    return w->result;
}
#endif

static IoHandle serverServe(int64_t id, int64_t capacity, int64_t limit, int64_t ms,
                            int64_t input, int64_t output, HttpHandler handler, int parallel) {
    size_t buffer = serverBuffer(input,output);
    int listener = tcpFd(id,1);
    if (!buffer || listener < 0 || currentRequest || capacity < 1 || capacity > 32 ||
        limit < 1 || ms < 1 || ms > INT32_MAX) return (IoHandle){0,ioArgumentError};
    Exchange *slots = calloc((size_t)capacity,sizeof *slots+buffer);
    if (!slots) return (IoHandle){0,ioOpenError};
#ifdef ARNIE_HTTP_THREADS
    ServerWorker workers[32] = {0};
    int ready[2] = {-1,-1};
    pthread_attr_t attr;
    void (*saved)(int) = SIG_ERR;
    if (parallel) {
        if (pipe(ready) || !tcpPrepare(ready[0]) || !tcpPrepare(ready[1]) || pthread_attr_init(&attr))
            goto unavailable;
        // Keep the process disposition stable across overlapping checked writes.
        if (pthread_attr_setstacksize(&attr,8*1024*1024) || (saved = signal(SIGPIPE,SIG_IGN)) == SIG_ERR) {
            pthread_attr_destroy(&attr);
            goto unavailable;
        }
    }
#endif
    char *data = (char *)(slots+capacity);
    Stream *owner = *ioFind(id);
    owner->borrowed = 1;
    owner->listener = 2; // suppress concurrent raw accepts in a handler
    for (int i=0; i<capacity; i++) slots[i].fd = -1;
    IoHandle result = {0};
    int active = 0, stop = 0;
    int retries = 0, waitForClose = 0;
    int64_t budget = ms*1000000, idle = tcpNow()+budget, retryAt = 0;
    while (!stop || active) {
        struct pollfd fds[34];
        nfds_t count = (nfds_t)capacity+1;
        int64_t now = tcpNow(), end = active ? now+budget : idle;
        if (!active && now >= idle) { result.r1 = ioTimeoutError; break; }
        int listenReady = !stop && active < capacity && !waitForClose;
        if (listenReady && now < retryAt) {
            listenReady = 0;
            if (retryAt < end) end = retryAt;
        }
        fds[0] = (struct pollfd){listenReady ? listener : -1,POLLIN,0};
        for (int i=0; i<capacity; i++) {
            Exchange *r = slots+i;
#ifdef ARNIE_HTTP_THREADS
            if (workers[i].running) {
                fds[i+1] = (struct pollfd){-1,0,0};
                continue;
            }
#endif
            fds[i+1] = (struct pollfd){r->fd,r->responding ? POLLOUT : POLLIN,0};
            if (r->fd >= 0 && r->end < end) end = r->end;
        }
#ifdef ARNIE_HTTP_THREADS
        if (parallel) fds[count++] = (struct pollfd){ready[0],POLLIN,0};
#endif
        if (poll(fds,count,end > now ? (int)((end-now+999999)/1000000) : 0) < 0) {
            if (errno == EINTR) continue;
            result.r1 = ioReadError;
            break;
        }
#ifdef ARNIE_HTTP_THREADS
        int done[32] = {0};
        if (parallel && fds[count-1].revents) {
            unsigned char ids[32];
            ssize_t n = read(ready[0],ids,sizeof ids);
            if (n < 0 && tcpRetry()) continue;
            if (n <= 0) { result.r1 = ioReadError; break; }
            for (ssize_t j=0; j<n; ++j) done[ids[j]] = 1;
        }
#endif
        for (int i=0; i<capacity; i++) {
            Exchange *r = slots+i;
            int status;
#ifdef ARNIE_HTTP_THREADS
            ServerWorker *w = workers+i;
            if (w->running) {
                if (!done[i]) continue;
                status = serverJoin(w);
            } else
#endif
            {
                if (r->fd < 0 || (!fds[i+1].revents && tcpNow() < r->end)) continue;
                status = serverStep(r,handler,parallel);
#ifdef ARNIE_HTTP_THREADS
                if (status == 2) {
                    *w = (ServerWorker){.slot=r,.handler=handler,.notify=ready[1],.index=(unsigned char)i};
                    if (!pthread_create(&w->thread,&attr,serverWork,w)) {
                        w->running = 1;
                        continue;
                    }
                    status = -1;
                    result.r1 = ioOpenError;
                    stop = 1;
                }
#endif
            }
#ifdef ARNIE_EXITING
            if (ARNIE_EXITING) goto finish;
#endif
            if (r->stop) stop = 1;
            if (status) {
                if (status > 0 && !r->automatic) ++result.r0;
                close(r->fd);
                r->fd = -1;
                waitForClose = 0;
                if (!--active) idle = tcpNow()+budget;
            }
        }
        if (!stop && fds[0].revents) {
            int fd = accept(listener,NULL,NULL);
            if (fd < 0 && retries < 3 && (tcpRetry() || errno == ECONNABORTED ||
                errno == EMFILE || errno == ENFILE || errno == ENOBUFS || errno == ENOMEM)) {
                // A pending response can release a descriptor. Keep polling its slot.
                waitForClose = active && (errno == EMFILE || errno == ENFILE);
                retryAt = tcpNow()+(10000000LL << retries);
                ++retries;
                continue;
            }
            int64_t request = tcpPrepare(fd) ? ioNewId() : 0;
            if (!request) {
                if (fd >= 0) close(fd);
                result.r1 = ioOpenError;
                stop = 1;
                continue;
            }
            retries = 0;
            int i = 0;
            while (slots[i].fd >= 0) ++i;
            slots[i] = (Exchange){.fd=fd,.id=request,.end=tcpNow()+budget,
                .data=data+i*buffer,.requestLimit=(size_t)input,.responseLimit=(size_t)output};
            ++active;
            if (!--limit) stop = 1;
        }
    }
#ifdef ARNIE_EXITING
finish:
#endif
#ifdef ARNIE_HTTP_THREADS
    if (parallel) {
        for (int i=0; i<capacity; i++) if (workers[i].running) serverJoin(workers+i);
        pthread_attr_destroy(&attr);
        signal(SIGPIPE,saved);
        close(ready[0]);
        close(ready[1]);
    }
#endif
    for (int i=0; i<capacity; i++) if (slots[i].fd >= 0) close(slots[i].fd);
    owner->listener = 1;
    owner->borrowed = 0;
    free(slots);
    return result;
#ifdef ARNIE_HTTP_THREADS
unavailable:
    if (ready[0] >= 0) close(ready[0]);
    if (ready[1] >= 0) close(ready[1]);
    free(slots);
    return (IoHandle){0,ioOpenError};
#endif
}

#ifdef ARNIE_HTTP_THREADS
static IoHandle ioHttpServeParallel(int64_t id, int64_t capacity, int64_t limit, int64_t ms, HttpHandler handler) {
    return serverServe(id,capacity,limit,ms,65536,65536,handler,1);
}
#endif

static IoHandle ioHttpServeLimited(int64_t id, int64_t capacity, int64_t limit, int64_t ms,
                                   int64_t input, int64_t output, HttpHandler handler) {
    return serverServe(id,capacity,limit,ms,input,output,handler,0);
}

static IoHandle ioHttpServe(int64_t id, int64_t capacity, int64_t limit, int64_t ms, HttpHandler handler) {
    return ioHttpServeLimited(id,capacity,limit,ms,65536,65536,handler);
}
