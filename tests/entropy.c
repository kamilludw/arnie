// Interpose only the generated call. Distinct streams and positions make
// accidental reuse observable without making claims about random collisions.
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <sys/wait.h>
#include <unistd.h>

static _Thread_local int calls, fail, cancel;
static _Thread_local uint64_t next;
static int source(void *out, size_t n) {
    assert(n == 256);
    calls++;
    memset(out,0xff,n);
    if (cancel) {
        assert(!pthread_cancel(pthread_self()));
        pthread_testcancel();
        abort();
    }
    if (fail) return -1;
    for (size_t i=0; i<n; i+=sizeof next, next++) {
        uint64_t bits = (next << 1) | 1;
        memcpy((char *)out+i,&bits,sizeof bits);
    }
    return 0;
}
static int refuse;
static int install(void (*prepare)(void), void (*parent)(void), void (*child)(void)) {
    return refuse ? -1 : pthread_atfork(prepare,parent,child);
}
#define pthread_atfork install
#define getentropy source
#define main program
#include "main.c"
#undef main

static void expect(int64_t value) {
    OptInt v = random_entropy();
    assert(v.present && v.value == value);
}

static void *worker(void *arg) {
    int64_t start = *(int *)arg * 10000;
    next = start;
    for (int i=0; i<4097; i++) {
        expect(start+i);
        assert(calls == i/32+1);
    }
    return NULL;
}

static void *interrupted(void *arg) {
    (void)arg;
    cancel = 1;
    random_entropy();
    abort();
}

int main(void) {
    // Keep the failed once-initialization isolated from the other checks.
    pid_t pid = fork();
    assert(pid >= 0);
    if (!pid) {
        refuse = 1;
        assert(!random_entropy().present && !calls);
        assert(!random_entropy().present && !calls);
        _exit(0);
    }
    int status;
    assert(waitpid(pid,&status,0) == pid && WIFEXITED(status) && !WEXITSTATUS(status));

    expect(0);
    pid = fork();
    assert(pid >= 0);
    if (!pid) {
        next = 100;
        fail = 1;
        assert(!random_entropy().present && calls == 2);
        fail = 0;
        expect(100);
        expect(101);
        assert(calls == 3);
        _exit(0);
    }
    assert(waitpid(pid,&status,0) == pid && WIFEXITED(status) && !WEXITSTATUS(status));
    for (int i=1; i<64; i++) {
        expect(i);
        assert(calls == i/32+1);
    }
    fail = 1;
    assert(!random_entropy().present && calls == 3);
    assert(!random_entropy().present && calls == 4);
    fail = 0;
    next = INT64_MAX;
    expect(INT64_MAX);
    assert(calls == 5);

    pthread_t t[8];
    int ids[8];
    void *result;
    assert(!pthread_create(t,NULL,interrupted,NULL));
    assert(!pthread_join(t[0],&result) && result == PTHREAD_CANCELED);
    for (int i=0; i<8; i++) {
        ids[i] = i+1;
        assert(!pthread_create(&t[i],NULL,worker,&ids[i]));
    }
    for (int i=0; i<8; i++) assert(!pthread_join(t[i],NULL));
    expect(0);
    assert(calls == 5);
}
