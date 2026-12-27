#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >look.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE S = {0}
    TALK TO THE HAND set.contains(S, 0)
    TALK TO THE HAND set.contains(S, -1)
ARN
"$1" fmt look.arn --check || exit 2
"$1" emit-c look.arn >look.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS look.c -o look || exit 2
./look >out 2>err || exit 2
printf 'AFFIRMATIVE\nNEGATIVE\n' | cmp - out || exit 2
if grep -qx 'ARC allocations=3 live=0 live_bytes=0 retains=1 releases=4' err; then
    echo 'RED: singleton, integer hit and miss allocated three strings'
    exit 1
fi
grep -qx 'ARC allocations=0 live=0 live_bytes=0 retains=0 releases=0' err || exit 2
