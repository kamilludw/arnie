#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS ROW
    XS: [int]
    N: int

IT'S SHOWTIME
    LIQUID METAL R = ROW(XS = [1, 2], N = 0)
    R = ROW(R, XS = list.put(R.XS, 0, 7), N = 3)
    TALK TO THE HAND R.XS[0] + R.N
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf '10\n' | cmp - out || exit 2
if printf 'LIST copied_bytes=16 capacity_changes=3\n' | cmp -s - err; then
    echo 'RED: list.put copies both integers in a uniquely owned record field'
    exit 1
fi
printf 'LIST copied_bytes=0 capacity_changes=2\n' | cmp - err || exit 2
