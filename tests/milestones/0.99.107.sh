#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL N = 0
    LIQUID METAL SUM = 0
    REPEAT N < 4
        REPEAT X in [2, 3, 2]
            SUM = SUM + X
        N = N + 1
    TALK TO THE HAND SUM
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c || exit 2
cc -std=c17 -DARNIE_LIST_STATS main.c -o app || exit 2
./app >out 2>stats || exit 2
printf '28\n' | cmp - out || exit 2
if grep -qx 'LIST copied_bytes=0 capacity_changes=8' stats; then
    echo 'RED: four direct literal loops changed list capacity eight times'
    exit 1
fi
grep -qx 'LIST copied_bytes=0 capacity_changes=0' stats || { cat stats >&2; exit 2; }
