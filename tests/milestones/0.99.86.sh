#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE N = -9223372036854775808
    TALK TO THE HAND string.fromInt(N)
    TALK TO THE HAND "{N}"
    TALK TO THE HAND N
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cat >probe.c <<'C' || exit 2
#include <stdio.h>
static int conversions;
#undef snprintf
#undef printf
#define snprintf(...) (++conversions, snprintf(__VA_ARGS__))
#define printf(...) (++conversions, printf(__VA_ARGS__))
#define main program
#include "main.c"
#undef main
int main(void) {
    int status = program();
    fprintf(stderr,"%d\n",conversions);
    return status;
}
C
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '%s\n' -9223372036854775808 -9223372036854775808 -9223372036854775808 | cmp - out || exit 2
if grep -qx 3 err; then
    echo 'RED: three decimal outputs invoke general-purpose formatting three times'
    exit 1
fi
printf '0\n' | cmp - err || exit 2
