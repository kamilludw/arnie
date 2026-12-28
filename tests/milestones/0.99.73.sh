#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE XS = [1, 2]
    STAY HERE YS = list.put(list.put(XS, 0, 7), 1, XS[0])
    TALK TO THE HAND XS[0] + YS[0] + YS[1]
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf '9\n' | cmp - out || exit 2
if grep -qx 'LIST copied_bytes=32 capacity_changes=4' err; then
    echo 'RED: nested list.put copies both two-element versions'
    exit 1
fi
grep -qx 'LIST copied_bytes=16 capacity_changes=3' err || exit 2
