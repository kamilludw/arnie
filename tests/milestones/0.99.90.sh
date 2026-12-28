#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
printf 'abcdefgh\n' >input || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("input")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE LINE, FOUND, ERR = ioReadLine(R, 8)
        STAY HERE CLOSED = ioClose(R)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND FOUND && LINE == bytes.encode("abcdefgh") && CLOSED == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
static int calls;
#undef fgetc
#define fgetc(file) (++calls, fgetc(file))
#define main program
#include "main.c"
#undef main
int main(int argc, char **argv) {
    int status = program(argc,argv);
    fprintf(stderr,"%d\n",calls);
    return status;
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
if grep -qx 9 err; then
    echo 'RED: reading eight bytes and LF calls locking fgetc nine times'
    exit 1
fi
grep -Eq '^[01]$' err || exit 2
