#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >short.arn <<'ARN' || exit 2
LEARN IT WELL SHOW(X: float) string
    TAKE IT BACK string.fromFloatShortest(X)

IT'S SHOWTIME
    TALK TO THE HAND SHOW(0.3)
ARN
if "$1" run short.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' 0.3 | cmp - out || exit 2
elif [ ! -s out ] && grep -Eq '^short.arn:2:(18: E019: unknown built-in call|25: E004: expected a built-in call)$' err; then
    echo 'RED: string.fromFloatShortest is unknown for 0.3 in a pure function'
    exit 1
else
    cat err >&2
    exit 2
fi
