#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE POINT, USED = bytes.readScalar(bytes.fromInt(226), 0, NEGATIVE)
    TALK TO THE HAND POINT == NO CHANCE
    TALK TO THE HAND USED
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:35: E021: expected bytes.readVarint call' err; then
    echo 'RED: bytes.readScalar cannot report an incomplete prefix'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n0\n' | cmp - out || exit 2
