#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE ROWS = [{"x": 42}]
    TALK TO THE HAND map.length(ROWS[0])
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:32: E010: nested lists are unsupported' err; then
    echo 'RED: the list literal rejects a map element as a nested list'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf '1\n' | cmp - out || exit 2
