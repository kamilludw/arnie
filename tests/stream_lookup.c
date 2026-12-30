#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

// Only interpose allocations from generated C, excluding libc and SQLite.
static int fail, live, comparisons, closing[8], closed;
static void *allocate(size_t n, size_t size, int zero) {
    if (fail && !--fail) return NULL;
    void *p = zero ? calloc(n,size) : malloc(size);
    if (p) live++;
    return p;
}
static void discard(void *p) {
    if (p) live--;
    free(p);
}
static int finish(FILE *f) {
    if (closed < 8) closing[closed++] = fileno(f);
    return fclose(f);
}
#define malloc(n) allocate(1,n,0)
#define calloc(n,s) allocate(n,s,1)
#define free discard
#define fclose finish
#define main program
#include "main.c"
#undef main

static String file = {0,"main.arn",8}, db = {0,":memory:",8}, query = {0,"select 1",8};
static int64_t ok(IoHandle h) {
    assert(!h.r1.present && h.r0 > 0);
    return h.r0;
}
#define ERROR(e,kind) do { OptIoError r=(e); assert(r.present && r.value.tag==io##kind##Error.value.tag); } while (0)

static void lifetimes(void) {
    int64_t first = ok(ioReader(&file));
    int fd = fileno(streams->file);
    String missing = {0,"absent",6};
    ERROR(ioReader(&missing).r1,Open);
    ERROR(ioClose(INT64_MIN),Argument);
    ERROR(ioClose(0),Argument);
    ERROR(ioOffset(INT64_MAX).r1,Argument);
    assert(!ioClose(first).present);
    int64_t outer = ok(ioReader(&file));
    assert(outer > first && fd == fileno(streams->file));
    ERROR(ioClose(first),Argument);
    streams->borrowed = 1;
    ERROR(ioClose(outer),Argument);
    streams->borrowed = 0;
    int64_t middle = ok(ioReader(&file));
    int a = fileno(streams->file);
    int64_t hole = ok(ioReader(&file));
    ok(ioReader(&file));
    int b = fileno(streams->file);
    assert(!ioClose(hole).present);
    ok(ioReader(&file));
    int c = fileno(streams->file);
    closed = 0;
    ioCleanup(middle);
    assert(closed == 2 && closing[0] == c && closing[1] == b);
    ioCleanup(outer);
    assert(closed == 3 && closing[2] == a && ioFile(outer));
    int64_t pool = ok(ioSqlPool(&db,4));
    for (int i=1; i<=4; i++) ERROR(ioClose(pool+i),Argument);
    int64_t request = ok(ioSqlRequest(pool,INT32_MAX));
    int64_t lease = ok(ioSqlCheckout(request));
    ERROR(ioClose(request),Argument);
    int64_t statement = ok(ioSqlPrepare(lease,&query));
    ERROR(ioClose(lease),Argument);
    ERROR(ioClose(pool),Argument);
    int64_t socket = ok(ioTcpListen(0));
    ERROR(ioOffset(socket).r1,Argument);
    ioCleanup(outer);
    ERROR(ioClose(socket),Argument);
    ERROR(ioClose(statement),Argument);
    ERROR(ioClose(lease),Argument);
    ERROR(ioClose(pool),Argument);
    assert(live == 1 && ioFile(outer));
    ioCleanup(0);
    assert(!streams && !live);
}

static void failures(void) {
    int64_t saved = ok(ioReader(&file));
    for (int i=1; i<=6; i++) {
        fail = i;
        ERROR(ioSqlPool(&db,4).r1,Open);
        assert(!fail && live == 1 && ioFile(saved));
    }
    int fd = open("main.arn",O_RDONLY);
    assert(fd >= 0);
    fail = 1;
    ERROR(tcpOwn(fd,0).r1,Open);
    assert(fcntl(fd,F_GETFD) == -1 && errno == EBADF);
    fprintf(stderr,"Injecting Stream allocation failure in ioReader\n");
    fail = 1;
    ERROR(ioReader(&file).r1,Open);
    assert(!fail && live == 1 && ioFile(saved));
    assert(fcntl(fd,F_GETFD) == -1 && errno == EBADF);
    ioCleanup(0);
    assert(!live);
}

static void scaling(int baseline) {
    int64_t ids[4096];
    int64_t pool = ok(ioSqlPool(&db,1));
    for (int i=0; i<4096; i++) {
        ids[i] = ok(ioSqlRequest(pool,INT32_MAX));
        int n = i+1;
        if (n != 8 && n != 32 && n != 128 && n != 512 && n != 4096) continue;
        assert(live == n+2);
        comparisons = 0;
        for (int j=0; j<n; j++) {
            int k = j%2 ? n-1-j/2 : j/2;
            assert((*ioFind(ids[k]))->id == ids[k]);
        }
        printf("%d requests: %d comparisons, %zu live Stream bytes\n",n,comparisons,(n+1)*sizeof(Stream));
        if (!baseline) assert(comparisons <= 64*n);
    }
    // Close in a permutation, checking both the removed ID and every next one.
    for (int i=0; i<4096; i++) {
        int64_t id = ids[(i*1553)%4096];
        assert(*ioFind(id) && !ioClose(id).present && !*ioFind(id));
    }
    assert(live == 2 && streams->id == pool);
    // A shared 40-bit suffix forces a long path even with few live IDs.
    for (int i=0; i<512; i++) {
        ioSerial += (INT64_C(1)<<40)-1;
        ids[i] = ok(ioSqlRequest(pool,INT32_MAX));
    }
    for (int i=0; i<512; i++) {
        comparisons = 0;
        assert(*ioFind(ids[i]));
        if (!baseline) assert(comparisons <= 64);
    }
    ioCleanup(pool);
    assert(live == 2 && !*ioFind(ids[0]));
    int64_t old = ok(ioSqlRequest(pool,INT32_MAX));
    for (int i=0; i<100000; i++) {
        ioSerial += (INT64_C(1)<<40)-1;
        int64_t id = ok(ioSqlRequest(pool,INT32_MAX));
        assert(*ioFind(old) && !ioClose(id).present && !*ioFind(id));
        assert(live == 3);
    }
    printf("after churn: %zu live Stream bytes\n",(live-1)*sizeof(Stream));
    ioSerial = INT64_MAX-1;
    assert(ok(ioReader(&file)) == INT64_MAX);
    ERROR(ioReader(&file).r1,Open);
    ERROR(ioSqlOpen(&db).r1,Open);
    ERROR(ioTcpListen(0).r1,Open);
    ioCleanup(0);
    assert(!live && !streams && !*ioFind(old));
}
int main(int argc, char **argv) {
    int baseline = argc == 2 && !strcmp(argv[1],"--measure");
    lifetimes();
    if (!baseline) failures();
    scaling(baseline);
}
