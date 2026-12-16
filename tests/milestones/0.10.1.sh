#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >grow.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL xs: [int] = []
    REPEAT list.length(xs) < 100000
        xs = list.append(xs, list.length(xs))
    STAY HERE old = xs
    xs = list.append(xs, -1)
    LIQUID METAL sum = 0
    REPEAT x in old
        sum += x
    TALK TO THE HAND sum
    TALK TO THE HAND list.length(old)
    TALK TO THE HAND old[99999]
    TALK TO THE HAND xs[100000]
ARN
"$1" fmt grow.arn --check || exit 2
"$1" emit-c grow.arn >grow.c || exit 2
cc -std=c17 -O2 -DARNIE_LIST_STATS grow.c -o grow || exit 2
./grow >out 2>err || exit 2
printf '%s\n' 4999950000 100000 99999 -1 | cmp - out || exit 2
if [ ! -s err ]; then
    echo 'RED: 100000 appends and one shared append produced no list storage counters'
    exit 1
fi
# One copy of the shared prefix, 17 geometric allocations and one fork.
grep -qx 'LIST copied_bytes=800000 capacity_changes=18' err || { cat err; exit 2; }
