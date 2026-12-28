#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS READING
    VALUE: int

IT'S SHOWTIME
    STAY HERE R = string.jsonDecode("\{\"VALUE\":12345\}", READING)
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TALK TO THE HAND R.VALUE
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS main.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '12345\n' | cmp - out || exit 2
grep -Eq '^ARC allocations=[0-9]+ live=0 live_bytes=0 retains=[0-9]+ releases=[0-9]+$' err || exit 2
if grep -q '^ARC allocations=2 ' err; then
    echo 'RED: decoding one integer allocated strings for both the key and number'
    exit 1
fi
grep -q '^ARC allocations=[01] ' err || exit 2
