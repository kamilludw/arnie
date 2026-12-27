#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL VALUES() [int]
    TAKE IT BACK [-3, 5, 7]

LEARN IT WELL EMPTY() [int]
    TAKE IT BACK []

IT'S SHOWTIME
    LIQUID METAL TOTAL = 0
    REPEAT TOTAL < 160
        STAY HERE XS = VALUES()
        STAY HERE ALSO = XS
        TOTAL += list.length(EMPTY()) + XS[0] + ALSO[1] + VALUES()[2] - 1
    TALK TO THE HAND TOTAL
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cat >probe.c <<'C' || exit 2
#include <stdlib.h>
static size_t allocations, live;
static void *allocate(size_t n) { ++allocations; ++live; return malloc(n); }
static void *grow(void *p, size_t n) { ++allocations; if (!p) ++live; return realloc(p,n); }
static void dispose(void *p) { if (p) --live; free(p); }
#define malloc allocate
#define realloc grow
#define free dispose
#define main generated_main
#include "main.c"
#undef main
int main(void) {
    int status = generated_main();
    printf("%zu\n", allocations);
    return status || live != 0;
}
C
cc -std=c17 -DARNIE_ARC_STATS probe.c -o probe || exit 2
./probe >out 2>err || exit 2
grep -q '^ARC allocations=0 live=0 live_bytes=0 ' err || exit 2
if printf '160\n120\n' | cmp -s - out; then
    echo 'RED: 40 reads of a constant list make 120 allocation calls'
    exit 1
fi
printf '160\n0\n' | cmp - out || exit 2
