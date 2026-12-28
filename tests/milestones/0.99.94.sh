#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT I < 8
        STAY HERE S = string.fromInt(9 + I % 2)
        TALK TO THE HAND S
        I += 1
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#include <stdlib.h>
static size_t calls, live;
static void *allocate(size_t n) { ++calls; ++live; return malloc(n); }
static void drop(void *p) { if (p) --live; free(p); }
#define malloc allocate
#define free drop
#define main program
#include "main.c"
#undef main
int main(void) {
    if (program() || live) return 2;
    printf("%zu\n",calls);
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '9\n10\n9\n10\n9\n10\n9\n10\n' >expected || exit 2
if { cat expected; echo 8; } | cmp -s - out; then
    echo 'RED: eight alternating decimal strings needed eight malloc calls'
    exit 1
fi
{ cat expected; echo 2; } | cmp - out || exit 2
