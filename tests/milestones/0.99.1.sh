#!/bin/sh
set -eu
compiler=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >indices.arn <<'ARN' || exit 2
IT'S SHOWTIME
    REPEAT I, _ in [1, 2]
        TALK TO THE HAND I
ARN
status=0
"$compiler" run indices.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq 'indices.arn:2:16: E003: expected name or index, name followed by in' err; then
    echo 'RED: REPEAT I, _ rejects the discarded element before printing 0 and 1'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && printf '0\n1\n' | cmp - out || exit 2
