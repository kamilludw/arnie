#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >angle.arn <<'ARN' || exit 2
LEARN IT WELL ANGLE(Y: float, X: float) float?
    TAKE IT BACK float.atan2(Y, X)

IT'S SHOWTIME
    STAY HERE A = ANGLE(-0.0, -1.0)
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND A
ARN
if "$1" run angle.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' -3.1415926535897931 | cmp - out || exit 2
elif [ ! -s out ] && grep -Eq '^angle.arn:2:(18: E019: unknown built-in call|24: E004: expected a built-in call)$' err; then
    echo 'RED: float.atan2 is unknown in a pure function measuring the negative x axis from below'
    exit 1
else
    cat err >&2
    exit 2
fi
