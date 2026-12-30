#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE PAIR = bytes.concat(bytes.fromInt(0), bytes.fromInt(255))
    TALK TO THE HAND bytes.fromInts([0, 255]) == PAIR
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -qx 'main\.arn:3:22: E019: unknown built-in call' err; then
    echo 'RED: bytes.fromInts([0, 255]) is an unknown built-in call'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
