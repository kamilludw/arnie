#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >parse.arn <<'ARN' || exit 2
LEARN IT WELL READ(S: string) float?
    TAKE IT BACK float.parse(S)

IT'S SHOWTIME
    STAY HERE VALUE = READ("-0012.5E-1")
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE
ARN
if "$1" run parse.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' -1.25 | cmp - out || exit 2
elif [ ! -s out ] && grep -Eq '^parse.arn:2:(18: E019: unknown built-in call|24: E004: expected a built-in call)$' err; then
    echo 'RED: float.parse is unknown for a signed decimal with exponent'
    exit 1
else
    cat err >&2
    exit 2
fi
