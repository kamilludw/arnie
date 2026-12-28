#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND int.shiftRight(-1, 1)
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:22: E019: unknown built-in call' err; then
    echo 'RED: int.shiftRight(-1, 1) is rejected as an unknown built-in'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf '9223372036854775807\n' | cmp - out || exit 2
