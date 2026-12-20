#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE IP = bytes.parseIP("::1")
    WHAT IF THIS IS A DREAM IP != NO CHANCE
        TALK TO THE HAND bytes.length(IP)
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: bytes.parseIP("::1") is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '16\n' | cmp - out || exit 2
