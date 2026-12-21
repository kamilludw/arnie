// Appended to generated C so both transports invoke exactly the same callback.
#include <assert.h>
#define LITERAL(s) ((String){.bytes=s,.length=sizeof(s)-1})
static int64_t previous;
static int halfClosed;
static String *reply(String *path, int64_t id) {
    assert(id != previous && ioHttpStop(previous).r1.present);
    previous = id;
    // The queued request can arrive before the client's FIN. Only the
    // half-closed loopback fixture expects EOF before checking cancellation.
    if (halfClosed) {
        Exchange *r = currentRequest;
        assert(!tcpWait(r->fd,POLLIN,r->end,ioReadError).present);
        char byte;
        assert(recv(r->fd,&byte,1,MSG_PEEK) == 0);
        assert(tcpNow() < r->end);
    }
    IoHandle cancelled = ioHttpCancelled(id);
    assert(!cancelled.r1.present);
    static String gone = LITERAL("gone"), bad = LITERAL("bad");
    if (cancelled.r0) return &gone;
    if (!strcmp(path->bytes,"/empty")) return &ioEmpty;
    if (!strcmp(path->bytes,"/nested")) {
        String request = LITERAL("GET /empty HTTP/1.1\r\nHost: a\r\n\r\n");
        IoResult nested = ioHttpTest(&request,0,(HttpHandler){.plain=reply});
        assert(nested.r1.present && nested.r1.value.tag == ioArgumentError.value.tag);
        assert(!ioHttpStatus(id,204).r1.present);
        return &bad;
    }
    if (!strcmp(path->bytes,"/bad")) {
        assert(ioHttpStatus(id,600).r1.present);
        assert(!ioHttpUnavailable(id).r1.present);
        return &bad;
    }
    if (!strcmp(path->bytes,"/large")) {
        static char data[65537];
        static String large = {.bytes=data,.length=sizeof data};
        return &large;
    }
    assert(!ioHttpStop(id).r1.present);
    assert(!ioHttpStatus(id,201).r1.present);
    String key = LITERAL("X-A"), value = LITERAL("two");
    IoResult first = ioHttpHeader(id,&key);
    assert(!first.r1.present);
    assert(!ioHttpAddHeader(id,&key,first.r0).r1.present);
    arc(first.r0,0);
    assert(!ioHttpAddHeader(id,&key,&value).r1.present);
    IoResult body = ioHttpBody(id);
    assert(!body.r1.present);
    return body.r0;
}

static HttpHandler handler = {.plain=reply};
static int64_t listener, port;

static void check(String request, int cancel, String expected, int network) {
    if (!network) {
        IoResult result = ioHttpTest(&request,cancel,handler);
        assert(result.r1.present == !expected.length);
        if (result.r1.present) assert(result.r1.value.tag == ioArgumentError.value.tag);
        assert(result.r0->length == expected.length);
        assert(!memcmp(result.r0->bytes,expected.bytes,expected.length));
        arc(result.r0,0);
    } else {
        IoHandle client = ioTcpConnect(port,2000);
        assert(!client.r1.present);
        IoHandle sent = ioTcpWrite(client.r0,&request,2000);
        assert(!sent.r1.present && sent.r0 == (int64_t)request.length);
        if (cancel) assert(!shutdown(tcpFd(client.r0,0),SHUT_WR));
        halfClosed = cancel;
        IoHandle done = ioHttpServe(listener,1,1,2000,handler);
        halfClosed = 0;
        assert(!done.r1.present && done.r0 == !!expected.length);
        size_t offset = 0;
        for (;;) {
            IoResult chunk = ioTcpRead(client.r0,65536,2000);
            assert(!chunk.r1.present);
            if (!chunk.r0->length) break;
            assert(offset+chunk.r0->length <= expected.length);
            assert(!memcmp(chunk.r0->bytes,expected.bytes+offset,chunk.r0->length));
            offset += chunk.r0->length;
            arc(chunk.r0,0);
        }
        assert(offset == expected.length && !ioClose(client.r0).present);
    }
    assert(ioHttpStop(previous).r1.present);
}

#define GET(path) LITERAL("GET /" path " HTTP/1.1\r\nHost: a\r\n\r\n")
#define OK "HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "
int main(int argc, char **argv) {
    int64_t start = tcpNow();
    IoHandle server = ioTcpListen(0);
    assert(!server.r1.present);
    listener = server.r0;
    IoHandle address = ioTcpPort(listener);
    assert(!address.r1.present);
    port = address.r0;
    int64_t setup = tcpNow()-start;
    for (int net=0; net<=1; ++net) {
        check(LITERAL("POST /?q HTTP/1.1\r\nHost: a\r\nX-A: one\r\nContent-Length: 2\r\n\r\na\0"),0,
              LITERAL("HTTP/1.1 201 \r\nConnection: close\r\nContent-Length: 2\r\nX-A: one\r\nX-A: two\r\n\r\na\0"),net);
        check(GET("bad"),0,LITERAL("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 3\r\n\r\nbad"),net);
        check(GET("nested"),0,LITERAL("HTTP/1.1 204 \r\nConnection: close\r\n\r\n"),net);
        check(LITERAL("HEAD /bad HTTP/1.1\r\nHost: a\r\n\r\n"),0,
              LITERAL("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 3\r\n\r\n"),net);
        check(GET("large"),0,LITERAL(""),net);
        check(GET("empty"),1,LITERAL(OK "4\r\n\r\ngone"),net);
        check(GET("empty"),0,LITERAL(OK "0\r\n\r\n"),net);
    }
    char padded[8193] = "GET /empty HTTP/1.1\r\nHost: a\r\nX-Pad: ";
    size_t prefix = strlen(padded);
    memset(padded+prefix,'a',sizeof padded-prefix);
    memcpy(padded+8188,"\r\n\r\n",4);
    check((String){.bytes=padded,.length=8192},0,LITERAL(OK "0\r\n\r\n"),0);
    int64_t last = previous;
    memcpy(padded+8188,"a\r\n\r\n",5);
    check((String){.bytes=padded,.length=8193},0,LITERAL(""),0);
    check(LITERAL("GET / HTTP/1.1\r\nHost: a\r\n"),0,LITERAL(""),0);
    check(LITERAL("GET / HTTP/1.1\r\nHost: a\r\n\r\nx"),0,LITERAL(""),0);
    check(LITERAL("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 1\r\n\r\n"),0,LITERAL(""),0);
    assert(last == previous);
    if (argc > 1) {
        printf("listener + port %lld ns\n",(long long)setup);
        for (int i=0; i<10; ++i) {
            int net = (i+i/2)%2;
            start = tcpNow();
            for (int n=0; n<1000; ++n)
                check(GET("empty"),0,LITERAL(OK "0\r\n\r\n"),net);
            printf("%s 1000 requests %lld ns\n",net?"loopback":"memory",(long long)(tcpNow()-start));
        }
    }
    assert(!ioClose(listener).present);
    return 0;
}
