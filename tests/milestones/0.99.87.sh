#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.search("aaaaaaaaaaaaaaaa", "b") == NO CHANCE
    TALK TO THE HAND bytes.search(bytes.encode("aaaaaaaaaaaaaaaa"), bytes.fromInt(98)) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <string.h>
static int comparisons;
#undef memcmp
#define memcmp(...) (++comparisons, memcmp(__VA_ARGS__))
#define main program
#include "main.c"
#undef main
int main(void) {
    int status = program();
    fprintf(stderr,"%d\n",comparisons);
    return status;
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '%s\n' AFFIRMATIVE AFFIRMATIVE | cmp - out || exit 2
if grep -qx 32 err; then
    echo 'RED: two single-byte misses call memcmp at all 32 positions'
    exit 1
fi
printf '0\n' | cmp - err || exit 2
