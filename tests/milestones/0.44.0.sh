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
            STAY HERE DATA, ERR = ioReadSome(R, 65536)
            WHAT IF THIS IS A DREAM ERR == NO CHANCE
                TALK TO THE HAND bytes.length(DATA)
            STAY HERE N, FIRST = ioWriteSome(W, bytes.encode("abcd"))
            WHAT IF THIS IS A DREAM FIRST == NO CHANCE
                TALK TO THE HAND N
            STAY HERE _, SECOND = ioWriteSome(W, bytes.encode("cd"))
            WHAT IF THIS IS A DREAM SECOND != NO CHANCE
                TALK TO THE HAND SECOND == IoError.Write
            STAY HERE X, RX = ioOffset(R)
            WHAT IF THIS IS A DREAM RX == NO CHANCE
                TALK TO THE HAND X
            STAY HERE Y, WY = ioOffset(W)
            WHAT IF THIS IS A DREAM WY == NO CHANCE
                TALK TO THE HAND Y
            TALK TO THE HAND ioClose(R) == NO CHANCE
            STAY HERE FINISH = ioClose(W)
            WHAT IF THIS IS A DREAM FINISH != NO CHANCE
                TALK TO THE HAND FINISH == IoError.Write
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:6:35: E004: expected SCREAMING_SNAKE_CASE, try IO_READ_SOME' err; then
        echo 'RED: compiler rejects ioReadSome on a one-byte reader'
        exit 1
    fi
    exit 2
}
cat >probe.c <<'C' || exit 2
#include <stdio.h>
#include <stdlib.h>
static size_t one(void *p,size_t n,size_t count,FILE *f) {
    if (n != 1 || count != 65536) abort();
    return fread(p,1,1,f);
}
static size_t partial(const void *p,size_t n,size_t count,FILE *f) {
    static int calls;
    if (n != 1 || count != (calls ? 2 : 4)) abort();
    return calls++ ? 0 : fwrite(p,1,2,f);
}
#define fread one
#define fwrite partial
#include "main.c"
C
cc -std=c17 probe.c -o probe || exit 2
printf abcd >in || exit 2
./probe >log || exit 2
printf ab | cmp - out || exit 2
printf '1\n2\nAFFIRMATIVE\n1\n2\nAFFIRMATIVE\nAFFIRMATIVE\n' | cmp - log || exit 2
