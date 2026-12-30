#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _, ISSUE = ioTcpRead(0, 1, 0)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TALK TO THE HAND ISSUE == IoError.Argument
ARN
"$1" emit-c main.arn >main.c || exit 2
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <poll.h>
#include <sys/socket.h>
#include <time.h>
static int clocks, polls, reads;
#define clock_gettime(...) (++clocks, clock_gettime(__VA_ARGS__))
#define poll(...) (++polls, poll(__VA_ARGS__))
#define recv(...) (++reads, recv(__VA_ARGS__))
#define main program
#include "main.c"
#undef main
int main(void) {
    IoHandle h = ioTcpListen(0), p = ioTcpPort(h.r0);
    assert(!h.r1.present && !p.r1.present);
    IoHandle c = ioTcpConnect(p.r0,2000), s = ioTcpAccept(h.r0,2000);
    assert(!c.r1.present && !s.r1.present);
    clocks = polls = reads = 0;
    IoResult r = ioTcpRead(s.r0,1,0);
    assert(r.r1.present && r.r1.value.tag == ioTimeoutError.value.tag);
    printf("%d %d %d\n",clocks,polls,reads);
    ioCleanup(0);
}
C
cc -std=c17 probe.c -o probe || exit 2
result=$(./probe) || exit 2
case "$result" in
    '3 1 0') echo 'RED: idle zero-budget read used three clock queries and a poll'; exit 1 ;;
    '0 0 1') exit 0 ;;
    *) echo "unexpected clock, poll and recv counts: $result" >&2; exit 2 ;;
esac
