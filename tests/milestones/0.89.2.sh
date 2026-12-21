#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE T = string.table(["a", "1", "bb", "2"], [2, 2], 1, 9)
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND T
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: string.table is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'a  1\nbb 2\n' | cmp - out || exit 2
