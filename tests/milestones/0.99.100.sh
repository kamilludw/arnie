#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.slice("A😀B", 1, 2)
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
[ ! -s out ] || exit 2
if [ "$status" = 1 ] && grep -qxF 'main.arn:2:22: E019: unknown built-in call' err; then
    echo 'RED: string.slice is unknown when selecting the middle emoji'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
"$1" run main.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '😀\n' | cmp - out || exit 2
