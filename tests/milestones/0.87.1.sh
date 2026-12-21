#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.join(string.cut("a=b=c", "="), "|")
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:41: E004: expected a built-in call' err; then
    echo 'RED: string.cut is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'a|b=c\n' | cmp - out || exit 2
