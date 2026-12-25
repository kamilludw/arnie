#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS ROW
    XS: [int]

LEARN IT WELL EXTEND(P: [ROW], X: int) int
    STAY HERE NEXT = list.append(P[0].XS, X)
    TAKE IT BACK NEXT[2]

IT'S SHOWTIME
    STAY HERE P = [ROW(XS = [1, 2])]
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(P, 11)
        STAY HERE B = EXTEND(P, 22)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND list.length(P[0].XS)
    TALK TO THE HAND P[0].XS[1]
ARN
"$1" emit-c main.arn >main.c || exit 2
cc -std=c17 -DARNIE_DETERMINISTIC -DARNIE_LIST_STATS main.c -o main || exit 2
./main >out 2>stats || exit 2
printf '11\n22\n2\n2\n' | cmp - out || exit 2
# Each child must copy its two 64-bit elements before extending the field.
if grep -qx 'LIST copied_bytes=16 capacity_changes=4' stats; then
    echo 'RED: only one child copied the shared two-element field'
    exit 1
fi
grep -qx 'LIST copied_bytes=32 capacity_changes=5' stats || { cat stats >&2; exit 2; }
