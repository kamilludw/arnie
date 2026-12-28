#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    REPEAT I in string.regex("abcdefgh", "a")
        TALK TO THE HAND I
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
sed '/^static uint32_t next_scalar(.*{$/a\
    ++decoded;
' main.c >counted.c || exit 2
cat >probe.c <<'C' || exit 2
static int decoded;
#define main program
#include "counted.c"
#undef main
int main(void) {
    int status = program();
    fprintf(stderr,"%d\n",decoded);
    return status;
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '0\n1\n' | cmp - out || exit 2
if grep -qx 9 err; then
    echo 'RED: matching the first character decodes the pattern and all eight input scalars'
    exit 1
fi
grep -Eq '^[23]$' err || exit 2
