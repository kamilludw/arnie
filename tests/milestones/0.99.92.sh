#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE W, ERR = ioWriter("data")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        HASTA LA VISTA, BABY 2
    LIQUID METAL I = 0
    REPEAT I < 32
        WHAT IF THIS IS A DREAM ioWriteChunk(W, bytes.encode("a")) != NO CHANCE
            HASTA LA VISTA, BABY 3
        STAY HERE N, FAIL = ioWriteSome(W, bytes.encode("b"))
        WHAT IF THIS IS A DREAM FAIL != NO CHANCE
            HASTA LA VISTA, BABY 4
        WHAT IF THIS IS A DREAM N != 1
            HASTA LA VISTA, BABY 4
        I += 1
    WHAT IF THIS IS A DREAM ioClose(W) != NO CHANCE
        ioStatus(5)
ARN
cat >main.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <signal.h>
static int calls;
#define signal(s,h) (calls += (s) == SIGPIPE, signal(s,h))
#define main program
C
"$1" emit-c main.arn >>main.c || exit 2
cat >>main.c <<'C' || exit 2
#undef main
int main(int argc,char **argv) {
    int status = program(argc,argv);
    printf("%d\n",calls);
    return status;
}
C
cc -std=c17 main.c -o probe || exit 2
calls=$(./probe) || exit 2
printf '%s' abababababababababababababababababababababababababababababababab | cmp - data || exit 2
case "$calls" in
    0) exit 0 ;;
    130) echo "RED: 64 short writes and close made 130 SIGPIPE signal calls"; exit 1 ;;
    *) echo "unexpected signal count $calls" >&2; exit 2 ;;
esac
