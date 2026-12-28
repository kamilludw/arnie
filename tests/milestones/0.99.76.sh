#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL XS = list.fill(3, 7)
    REPEAT list.length(XS) > 0
        TALK TO THE HAND XS[0]
        XS = XS[1..list.length(XS)]
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf '7\n7\n7\n' | cmp - out || exit 2
if printf 'LIST copied_bytes=24 capacity_changes=3\n' | cmp -s - err; then
    echo 'RED: draining three private integers copies the two surviving suffixes (24 bytes)'
    exit 1
fi
printf 'LIST copied_bytes=0 capacity_changes=1\n' | cmp - err || exit 2
