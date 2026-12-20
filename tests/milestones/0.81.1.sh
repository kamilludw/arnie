#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DATA = bytes.writeVarint(-65)
    STAY HERE VALUE, USED = bytes.readVarint(DATA, 0)
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE
        TALK TO THE HAND USED
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:28: E004: expected a built-in call' err; then
    echo 'RED: bytes.writeVarint(-65) is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '%s\n' -65 2 | cmp - out || exit 2
