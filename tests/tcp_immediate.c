// Count calls in the emitted runtime only. Setup and readiness barriers use libc.
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <poll.h>
#include <sys/socket.h>
#include <time.h>

static int clocks, polls, reads, fault, scripted;
static int observe_clock(clockid_t id, struct timespec *t) {
    ++clocks;
    if (!scripted) return clock_gettime(id,t);
    assert(id == CLOCK_MONOTONIC);
    // Report elapsed times of 0, 1, 2, 3 and 5 ms.
    *t = (struct timespec){1,(clocks < 5 ? clocks-1 : 5)*1000000L};
    return 0;
}
static int observe_poll(struct pollfd *p, nfds_t n, int ms) {
    ++polls;
    if (scripted) {
        assert(ms == 6-2*polls);
        if (polls == 1) { errno = EINTR; return -1; }
    }
    return poll(p,n,ms);
}
static ssize_t observe_recv(int fd, void *data, size_t n, int flags) {
    ++reads;
    if (fault) {
        errno = fault;
        fault = 0;
        return -1;
    }
    return recv(fd,data,n,flags);
}
#define clock_gettime observe_clock
#define poll observe_poll
#define recv observe_recv
#define main program
#include "main.c"
#undef main
#undef recv
#undef poll
#undef clock_gettime

static void check(const char *name, int64_t id, int count, int64_t ms,
                  OptIoError error, const char *bytes, size_t size) {
    clocks = polls = reads = 0;
    IoResult r = ioTcpRead(id,count,ms);
    assert(r.r1.present == error.present && (!error.present || r.r1.value.tag == error.value.tag));
    assert(r.r0->length == size && (!size || !memcmp(r.r0->bytes,bytes,size)));
    arc(r.r0,0);
    assert(!fault);
    printf("%s %d %d %d\n",name,clocks,polls,reads);
}

static void ready(int fd) {
    struct pollfd p = {fd,POLLIN,0};
    assert(poll(&p,1,2000) == 1);
}

int main(void) {
    IoHandle h = ioTcpListen(0), p = ioTcpPort(h.r0);
    assert(!h.r1.present && !p.r1.present);
    IoHandle c = ioTcpConnect(p.r0,2000), s = ioTcpAccept(h.r0,2000);
    assert(!c.r1.present && !s.r1.present);
    int fd = tcpFd(s.r0,0), mode = fcntl(fd,F_GETFL);
    assert(mode >= 0 && (mode & O_NONBLOCK));
    OptIoError ok = {0};
    check("listener",h.r0,0,0,ioArgumentError,NULL,0);
    check("negative",s.r0,-1,0,ioArgumentError,NULL,0);
    check("oversize",s.r0,65537,0,ioArgumentError,NULL,0);
    check("early",s.r0,0,-1,ioArgumentError,NULL,0);
    check("late",s.r0,0,(int64_t)INT32_MAX+1,ioArgumentError,NULL,0);
    check("idle",s.r0,1,0,ioTimeoutError,NULL,0);
    assert(send(tcpFd(c.r0,0),"\0XY",3,0) == 3);
    ready(fd);
    check("empty",s.r0,0,0,ok,NULL,0);
    fault = EINTR;
    check("interrupted",s.r0,1,0,ioTimeoutError,NULL,0);
    fault = EWOULDBLOCK;
    check("lost",s.r0,1,0,ioTimeoutError,NULL,0);
    fault = ECONNRESET;
    check("failed",s.r0,1,0,ioReadError,NULL,0);
    check("prefix",s.r0,1,0,ok,"\0",1);
    ready(fd);
    // Interrupted poll, then interrupted receive right at the original deadline.
    scripted = 1;
    fault = EINTR;
    check("deadline",s.r0,1,5,ioTimeoutError,NULL,0);
    scripted = 0;
    fault = EAGAIN;
    check("retry",s.r0,1,INT32_MAX,ok,"X",1);
    ready(fd);
    check("data",s.r0,65536,0,ok,"Y",1);
    assert(!ioClose(c.r0).present);
    ready(fd);
    check("eof",s.r0,1,0,ok,NULL,0);
    assert(fcntl(fd,F_GETFL) == mode);
    assert(!ioClose(s.r0).present);
    check("stale",s.r0,1,0,ioArgumentError,NULL,0);
    ioCleanup(0);
    assert(!streams && !arc_live);
}
