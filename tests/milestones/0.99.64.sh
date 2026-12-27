#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >small.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 8
        XS = list.append(XS, list.length(XS))
    TALK TO THE HAND XS[7]
ARN
"$1" fmt small.arn --check || exit 2
"$1" emit-c small.arn >small.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#include <stdlib.h>
static size_t calls;
static void *allocate(size_t n) { ++calls; return malloc(n); }
static void *grow(void *p, size_t n) { ++calls; return realloc(p,n); }
#define malloc allocate
#define realloc grow
#define main program
#include "small.c"
#undef main
int main(void) {
    if (program()) return 2;
    fprintf(stderr,"%zu\n",calls);
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '7\n' | cmp - out || exit 2
if printf '5\n' | cmp -s - err; then
    echo 'RED: eight integer appends required five malloc or realloc calls'
    exit 1
fi
[ "$(wc -l <err)" -eq 1 ] && grep -qx '[1-3]' err || exit 2
