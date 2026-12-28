#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.split("AA", "") == ["A", "A"]
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
if grep -qx 'ARC allocations=2 live=0 live_bytes=0 retains=2 releases=4' err; then
    echo 'RED: splitting AA allocates two single-character strings'
    exit 1
fi
grep -qx 'ARC allocations=0 live=0 live_bytes=0 retains=0 releases=0' err || exit 2
