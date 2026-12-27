#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE A = bytes.encode("tag")
    TALK TO THE HAND bytes.equalConstantTime(A, A)
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:3:28: E004: expected a built-in call' err; then
    echo "RED: bytes.equalConstantTime rejected equal buffers"
    exit 1
fi
[ "$status" = 0 ] && [ ! -s out ] && [ ! -s err ] || { cat err >&2; exit 2; }
"$1" run main.arn >out 2>err || { cat err >&2; exit 2; }
[ ! -s err ] && printf 'AFFIRMATIVE\n' | cmp - out || exit 2
