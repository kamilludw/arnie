#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE N = int.parseBase("-002A", 16)
    WHAT IF THIS IS A DREAM N != NO CHANCE
        STAY HERE S = string.fromIntBase(N, 2)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND S
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:23: E004: expected a built-in call' err; then
    echo 'RED: int.parseBase is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '%s\n' -101010 | cmp - out || exit 2
