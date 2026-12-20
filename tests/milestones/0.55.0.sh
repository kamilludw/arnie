#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU PROBLEM
    MISSING

LEARN IT WELL FETCH(N: int) (int, PROBLEM?)
    WHAT IF THIS IS A DREAM N < 0
        TAKE IT BACK 0, PROBLEM.MISSING
    TAKE IT BACK N, NO CHANCE

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A, E = FETCH(42)
        STAY HERE B, F = FETCH(-1)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND A
    WHAT IF THIS IS A DREAM F == NO CHANCE
        TALK TO THE HAND B
    I GUESS NOT
        TALK TO THE HAND F == PROBLEM.MISSING
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:10:5: E007: unknown assignment target' err; then
        echo 'RED: HE HAD TO SPLIT parsed as assignment'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
# Hold one worker until the other returns. Trace actual joins before output.
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
typedef struct { void *(*fn)(void *); void *arg; int wait; } Child;
static Child children[2];
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t ready = PTHREAD_COND_INITIALIZER;
static int finished, launched;
static void *ordered(void *ptr) {
    Child *child = ptr;
    pthread_mutex_lock(&lock);
    while (child->wait && !finished) pthread_cond_wait(&ready,&lock);
    pthread_mutex_unlock(&lock);
    void *result = child->fn(child->arg);
    pthread_mutex_lock(&lock);
    finished++;
    pthread_cond_signal(&ready);
    pthread_mutex_unlock(&lock);
    return result;
}
static int launch(pthread_t *t, const pthread_attr_t *attr, void *(*fn)(void *), void *arg) {
    if (launched >= 2) abort();
    alarm(10);
    Child *child = &children[launched];
    *child = (Child){fn,arg,launched++ == atoi(getenv("WAIT"))};
    return pthread_create(t,attr,ordered,child);
}
static int joined(pthread_t t, void **out) {
    int rc = pthread_join(t,out);
    if (!rc) puts("joined");
    return rc;
}
#define pthread_create launch
#define pthread_join joined
#include "main.c"
C
cc -std=c17 probe.c -o run || exit 2
printf 'joined\njoined\n42\nAFFIRMATIVE\n' >want || exit 2
for order in 0 1; do
    WAIT=$order ./run >actual || exit 2
    cmp want actual || exit 2
done
