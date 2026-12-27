#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL EXTEND(XS: [int], X: int) [int]
    TAKE IT BACK list.append(XS, X)

IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 128
        XS = EXTEND(XS, list.length(XS))
    TALK TO THE HAND XS[0] + XS[127] + list.length(XS)
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS -DARNIE_ARC_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf '255\n' | cmp - out || exit 2
grep -q '^ARC allocations=0 live=0 live_bytes=0 ' err || exit 2
if grep -qx 'LIST copied_bytes=65024 capacity_changes=128' err; then
    echo 'RED: 128 appends through EXTEND copy 65024 bytes'
    exit 1
fi
grep -qx 'LIST copied_bytes=0 capacity_changes=8' err || exit 2
