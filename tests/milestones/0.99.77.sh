#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL XS = list.fill(4, 7)
    REPEAT X in XS[1..3]
        TALK TO THE HAND X
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf '7\n7\n' | cmp - out || exit 2
if printf 'LIST copied_bytes=16 capacity_changes=2\n' | cmp -s - err; then
    echo 'RED: iterating two integers allocates a slice and copies 16 bytes'
    exit 1
fi
printf 'LIST copied_bytes=0 capacity_changes=1\n' | cmp - err || exit 2
