#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL BUF = bytes.encode("")
    REPEAT bytes.length(BUF) < 128
        BUF = bytes.concat(BUF, bytes.encode("."))
    LIQUID METAL I = 0
    REPEAT I < 64
        STAY HERE BE = bytes.writeBE(BUF, I, 2, 16706)
        WHAT IF THIS IS A DREAM BE != NO CHANCE
            BUF = BE
        I += 2
    I = 0
    REPEAT I < 64
        STAY HERE LE = bytes.writeLE(BUF, I + 64, 2, 16706)
        WHAT IF THIS IS A DREAM LE != NO CHANCE
            BUF = LE
        I += 2
    TALK TO THE HAND bytes.length(BUF)
    TALK TO THE HAND bytes.at(BUF, 62)
    TALK TO THE HAND bytes.at(BUF, 63)
    TALK TO THE HAND bytes.at(BUF, 126)
    TALK TO THE HAND bytes.at(BUF, 127)
ARN
cat >probe.h <<'C' || exit 2
#include <string.h>
#include <stdio.h>
static size_t copied;
static void report(void) { fprintf(stderr, "copied=%zu\n", copied); }
#undef memcpy
#undef memmove
#define memcpy(d,s,n) (copied += (n), memcpy(d,s,n))
#define memmove(d,s,n) (copied += (n), memmove(d,s,n))
C
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
sed '/^int main(void){/a\
atexit(report);
' main.c >probe.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS -include probe.h probe.c -o main || exit 2
./main >out 2>err || exit 2
printf '128\n65\n66\n66\n65\n' | cmp - out || exit 2
grep -q '^ARC allocations=.* live=0 live_bytes=0 ' err || exit 2
if grep -qx 'copied=16448' err; then
    echo 'RED: building 128 bytes and writing 64 fields copies 16448 bytes'
    exit 1
fi
awk -F= '/^copied=[0-9]+$/ && $2 >= 128 && $2 <= 512 { ok=1 } END { exit !ok }' err || exit 2
