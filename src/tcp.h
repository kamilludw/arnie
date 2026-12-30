// Loopback only. Keep descriptors nonblocking even after readiness.
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <sys/socket.h>
#include <time.h>

static int tcpPrepare(int fd) {
    return fd >= 0 && fcntl(fd,F_SETFD,FD_CLOEXEC) == 0 &&
           fcntl(fd,F_SETFL,O_NONBLOCK) == 0;
}

static IoHandle tcpFail(int fd, OptIoError error) {
    if (fd >= 0) close(fd);
    return (IoHandle){0,error};
}

static IoHandle tcpOwn(int fd, int listener) {
    if (ioSerial == INT64_MAX) return tcpFail(fd,ioOpenError);
    Stream *s = malloc(sizeof *s);
    if (!s) return tcpFail(fd,ioOpenError);
    *s = (Stream){.next=streams,.id=ioNewId(),.fd=fd,.listener=listener};
    if (!s->id) { free(s); return tcpFail(fd,ioOpenError); }
    streams = s;
    ioIndex(s);
    return (IoHandle){s->id,{0}};
}

static int tcpFd(int64_t id, int listener) {
    Stream *s = *ioFind(id);
    return s && s->fd >= 0 && !s->file && !s->http && s->listener == listener ? s->fd : -1;
}

static struct sockaddr_in tcpAddress(int64_t port) {
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_addr.s_addr = htonl(0x7f000001u); // 127.0.0.1
    a.sin_port = htons((uint16_t)port);
    return a;
}

static IoHandle ioTcpListen(int64_t port) {
    if (port < 0 || port > 65535) return (IoHandle){0,ioArgumentError};
    struct sockaddr_in a = tcpAddress(port);
    int fd = socket(AF_INET,SOCK_STREAM,0);
    // Allow restart during TIME_WAIT while keeping active listeners exclusive.
    int reuse = 1;
    if (!tcpPrepare(fd) || setsockopt(fd,SOL_SOCKET,SO_REUSEADDR,&reuse,sizeof reuse) ||
        bind(fd,(struct sockaddr *)&a,sizeof a) || listen(fd,SOMAXCONN))
        return tcpFail(fd,ioOpenError);
    return tcpOwn(fd,1);
}

static IoHandle ioTcpPort(int64_t id) {
    int fd = tcpFd(id,1);
    if (fd < 0) return (IoHandle){0,ioArgumentError};
    struct sockaddr_in a;
    socklen_t size = sizeof a;
    if (getsockname(fd,(struct sockaddr *)&a,&size)) return (IoHandle){0,ioOpenError};
    return (IoHandle){ntohs(a.sin_port),{0}};
}

static int64_t tcpNow(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

// A zero budget allows a single readiness probe. Interrupts and lost
// readiness consume the original budget instead of restarting the timer.
static OptIoError tcpWait(int fd, short events, int64_t end, OptIoError failure) {
    struct pollfd p = {fd,events,0};
    for (;;) {
        int64_t left = end - tcpNow();
        int ms = left > 0 ? (int)((left+999999)/1000000) : 0;
        int ready = poll(&p,1,ms);
        if (ready > 0) return (OptIoError){0};
        if (ready < 0 && errno != EINTR) return failure;
        if (tcpNow() >= end) return ioTimeoutError;
    }
}

static IoHandle ioTcpConnect(int64_t port, int64_t ms) {
    if (port < 1 || port > 65535 || ms < 0 || ms > INT32_MAX)
        return (IoHandle){0,ioArgumentError};
    int64_t end = tcpNow() + ms*1000000;
    struct sockaddr_in a = tcpAddress(port);
    int fd = socket(AF_INET,SOCK_STREAM,0);
    if (!tcpPrepare(fd)) return tcpFail(fd,ioOpenError);
    if (connect(fd,(struct sockaddr *)&a,sizeof a)) {
        if (errno != EINPROGRESS && errno != EINTR) return tcpFail(fd,ioOpenError);
        OptIoError e = tcpWait(fd,POLLOUT,end,ioOpenError);
        if (e.present) return tcpFail(fd,e);
        int error;
        socklen_t size = sizeof error;
        if (getsockopt(fd,SOL_SOCKET,SO_ERROR,&error,&size) || error)
            return tcpFail(fd,ioOpenError);
    }
    return tcpOwn(fd,0);
}

static int tcpRetry(void) {
    return errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK;
}

static IoHandle ioTcpAccept(int64_t id, int64_t ms) {
    int server = tcpFd(id,1);
    if (server < 0 || ms < 0 || ms > INT32_MAX) return (IoHandle){0,ioArgumentError};
    int64_t end = tcpNow() + ms*1000000;
    for (;;) {
        OptIoError e = tcpWait(server,POLLIN,end,ioOpenError);
        if (e.present) return (IoHandle){0,e};
        int fd = accept(server,NULL,NULL);
        if (fd >= 0) return tcpPrepare(fd) ? tcpOwn(fd,0) : tcpFail(fd,ioOpenError);
        if (!tcpRetry()) return (IoHandle){0,ioOpenError};
        if (tcpNow() >= end) return (IoHandle){0,ioTimeoutError};
    }
}

static IoResult ioTcpRead(int64_t id, int64_t count, int64_t ms) {
    int fd = tcpFd(id,0);
    if (fd < 0 || count < 0 || count > 65536 || ms < 0 || ms > INT32_MAX)
        return (IoResult){&ioEmpty,ioArgumentError};
    if (!count) return (IoResult){&ioEmpty,{0}};
    int64_t end = ms ? tcpNow() + ms*1000000 : 0;
    char buffer[65536];
    for (;;) {
        // The descriptor is nonblocking, so recv itself can probe a zero budget.
        if (ms) {
            OptIoError e = tcpWait(fd,POLLIN,end,ioReadError);
            if (e.present) return (IoResult){&ioEmpty,e};
        }
        ssize_t n = recv(fd,buffer,(size_t)count,0);
        if (n >= 0) {
            Part part = {buffer,(size_t)n};
            return (IoResult){n ? build_string(&part,1,0,0,0,0) : &ioEmpty,{0}};
        }
        if (!tcpRetry()) return (IoResult){&ioEmpty,ioReadError};
        if (!ms || tcpNow() >= end) return (IoResult){&ioEmpty,ioTimeoutError};
    }
}

static IoHandle ioTcpWrite(int64_t id, String *data, int64_t ms) {
    int fd = tcpFd(id,0);
    if (fd < 0 || ms < 0 || ms > INT32_MAX) return (IoHandle){0,ioArgumentError};
    if (!data->length) return (IoHandle){0,{0}};
    size_t count = data->length > 65536 ? 65536 : data->length;
    int64_t end = tcpNow() + ms*1000000;
    for (;;) {
        OptIoError e = tcpWait(fd,POLLOUT,end,ioWriteError);
        if (e.present) return (IoHandle){0,e};
        ssize_t n = send(fd,data->bytes,count,MSG_NOSIGNAL);
        if (n > 0) return (IoHandle){n,{0}};
        if (!n || !tcpRetry()) return (IoHandle){0,ioWriteError};
        if (tcpNow() >= end) return (IoHandle){0,ioTimeoutError};
    }
}
