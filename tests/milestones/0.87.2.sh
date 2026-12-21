#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND list.length(bytes.split(bytes.fromInt(255), bytes.fromInt(255)))
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:40: E004: expected a built-in call' err; then
    echo 'RED: bytes.split is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '2\n' | cmp - out || exit 2
