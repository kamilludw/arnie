#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >join.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE XS = list.concat([1], [2])
    TALK TO THE HAND XS[1]
ARN
if "$1" run join.arn >out 2>err; then
    [ ! -s err ] || exit 2
    printf '2\n' | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -qx 'join\.arn:2:20: E019: unknown built-in call' err; then
    echo 'RED: list.concat([1], [2]) rejected as an unknown built-in'
    exit 1
else
    cat err >&2
    exit 2
fi
