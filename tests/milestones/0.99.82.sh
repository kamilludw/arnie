#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT I < 8
        HE HAD TO SPLIT
            STAY HERE X = DOUBLE(I)
            STAY HERE Y = DOUBLE(I + 1)
        TALK TO THE HAND X + Y
        I += 1
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c || exit 2
cat >probe.c <<'C' || exit 2
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>
static int start(pthread_t *t, const pthread_attr_t *a, void *(*fn)(void *), void *p) {
    alarm(10);
    int rc = pthread_create(t,a,fn,p);
    if (!rc) puts("created");
    return rc;
}
#define pthread_create start
#include "main.c"
C
cc -std=c17 -pthread probe.c -o probe || exit 2
ARNIE_TASK_TRACE=1 ./probe >out 2>trace || exit 2
sed '/^created$/d' out >answer || exit 2
printf '2\n6\n10\n14\n18\n22\n26\n30\n' | cmp - answer || exit 2
[ "$(grep -c ' call thread$' trace)" = 16 ] || exit 2
[ "$(grep -c '^task join ' trace)" = 16 ] || exit 2
n=$(grep -cx created out) || exit 2
if [ "$n" = 16 ]; then
    echo 'RED: eight two-call suites create 16 pthreads'
    exit 1
fi
[ "$n" -le 4 ] || exit 2
