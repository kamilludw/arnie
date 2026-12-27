#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE ITEMS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
        16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31,
        32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47,
        48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63]
    TALK TO THE HAND list.length(ITEMS)
    TALK TO THE HAND ITEMS[63]
ARN
"$1" run main.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '64\n63\n' | cmp - out || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
calls=$(awk '/ = list_append\(v/ {n++} END {print n+0}' main.c) || exit 2
if [ "$calls" = 64 ]; then
    echo 'RED: native C appends each of 64 literal integers separately'
    exit 1
fi
[ "$calls" = 0 ] || exit 2
