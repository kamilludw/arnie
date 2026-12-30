#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL SCALE(XS: [float], RATE: float) [float]
    LIQUID METAL YS: [float] = []
    REPEAT X in XS
        YS = list.append(YS, X * RATE + 1.0)
    TAKE IT BACK YS

IT'S SHOWTIME
    STAY HERE VALUES = SCALE(list.fill(16, 2.0), 3.0)
    TALK TO THE HAND list.length(VALUES)
    TALK TO THE HAND VALUES[15]
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -O2 -DARNIE_LIST_STATS main.c -o probe || exit 2
./probe >out 2>err || exit 2
printf '16\n7\n' | cmp - out || exit 2
# list.fill contributes one change. The accumulator needs one more.
if printf 'LIST copied_bytes=0 capacity_changes=6\n' | cmp -s - err; then
    echo 'RED: appending 16 floats grew the accumulator five times with zero explicit bytes copied'
    exit 1
fi
printf 'LIST copied_bytes=0 capacity_changes=2\n' | cmp - err || exit 2
