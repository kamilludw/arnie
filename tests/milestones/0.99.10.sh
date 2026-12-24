#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL PAIR() (int, int)
    TAKE IT BACK 40, 2

LEARN IT WELL FORWARD() (int, int)
    TAKE IT BACK PAIR()

IT'S SHOWTIME
    STAY HERE A, B = FORWARD()
    TALK TO THE HAND A + B
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq 'main.arn:5:18: E021: bind exactly one target per result' err; then
    echo 'RED: TAKE IT BACK rejects an exact pair from another function'
    exit 1
fi
printf '42\n' >expected || exit 2
[ "$status" = 0 ] && [ ! -s err ] && cmp expected out || { cat err >&2; exit 2; }
