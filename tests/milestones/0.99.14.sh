#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND list.put([1], 0, 2)[0]
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:22: E004: expected SCREAMING_SNAKE_CASE, try LIST' err; then
    echo 'RED: list.put([1], 0, 2) is rejected at the list namespace'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf '2\n' | cmp - out || exit 2
