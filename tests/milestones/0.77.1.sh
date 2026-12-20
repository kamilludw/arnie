#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, A = ioReader("in")
    WHAT IF THIS IS A DREAM A == NO CHANCE
        STAY HERE W, B = ioWriter("out")
        WHAT IF THIS IS A DREAM B == NO CHANCE
            STAY HERE HEAD, FOUND, ERR = ioReadExact(R, 3)
            WHAT IF THIS IS A DREAM ERR == NO CHANCE
                TALK TO THE HAND FOUND
                TALK TO THE HAND bytes.length(HEAD)
            STAY HERE N, ISSUE = ioCopy(R, W, 5)
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND N
            STAY HERE END, OK, E = ioReadExact(R, 1)
            WHAT IF THIS IS A DREAM E == NO CHANCE
                TALK TO THE HAND OK
                TALK TO THE HAND END == bytes.encode("!")
            TALK TO THE HAND ioClose(R) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q 'E004: expected SCREAMING_SNAKE_CASE, try IO_READ_EXACT$' err; then
        echo 'RED: compiler rejects ioReadExact before a bounded stream copy'
        exit 1
    fi
    exit 2
}
cat >probe.c <<'C' || exit 2
#include <stdio.h>
static size_t pair(void *p,size_t n,size_t count,FILE *f) {
    return fread(p,n,count > 2 ? 2 : count,f);
}
static size_t single(const void *p,size_t n,size_t count,FILE *f) {
    return fwrite(p,n,count ? 1 : 0,f);
}
#define fread pair
#define fwrite single
#include "main.c"
C
cc -std=c17 probe.c -o probe || exit 2
printf 'abcdefgh!' >in || exit 2
./probe >log || exit 2
printf defgh | cmp - out || exit 2
printf 'AFFIRMATIVE\n3\n5\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' | cmp - log || exit 2
