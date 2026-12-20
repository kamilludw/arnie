#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >source <<'ARN' || exit 2
WHAT THE HELL ARE YOU OUTCOME
    OK(int)
    BAD(int)

LEARN IT WELL WORK(N: int) OUTCOME
    WHAT IF THIS IS A DREAM N % 7 == 0
        TAKE IT BACK OUTCOME.BAD(N)
    TAKE IT BACK OUTCOME.OK(N * 2)

IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 10000
        XS = list.append(XS, list.length(XS))
    STAY HERE YS = task.workers(XS, 1, WORK)
    TALK TO THE HAND list.length(YS)
    LIQUID METAL I = 0
    REPEAT I < list.length(YS)
        WHAT IF THIS IS A DREAM YS[I] != WORK(I)
            TALK TO THE HAND I
        I += 1
ARN
# Count every native launch and join. Even a short-lived thread counts until joined.
cat >probe.h <<'C' || exit 2
#include <pthread.h>
#include <stdlib.h>
#include <stdio.h>
static int launched, outstanding;
static void done(void) {
    if (launched != LIMIT || outstanding) abort();
    puts("joined");
}
static int start(pthread_t *t, const pthread_attr_t *a, void *(*f)(void *), void *p) {
    if (!launched && atexit(done)) abort();
    if (++outstanding > LIMIT || pthread_create(t,a,f,p)) abort();
    ++launched;
    return 0;
}
static int finish(pthread_t t, void **v) {
    if (pthread_join(t,v) || --outstanding < 0) abort();
    return 0;
}
#define pthread_create start
#define pthread_join finish
C
for n in 1 2 8; do
    sed "s/XS, 1, WORK/XS, $n, WORK/" source >main.arn || exit 2
    "$1" emit-c main.arn >main.c 2>err || {
        status=$?
        cat err >&2
        if [ "$status" = 1 ] && grep -Fxq 'main.arn:14:20: E004: expected SCREAMING_SNAKE_CASE, try TASK' err; then
            echo 'RED: task.workers rejected before processing 10000 ordered outcomes'
            exit 1
        fi
        exit 2
    }
    "$1" fmt main.arn --check || exit 2
    grep -q pthread_create main.c || exit 2
    cc -std=c17 -include probe.h -DLIMIT="$n" main.c -o run || exit 2
    ./run >out || exit 2
    printf '10000\njoined\n' | cmp - out || exit 2
done
