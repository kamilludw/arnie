#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >round.arn <<'ARN' || exit 2
LEARN IT WELL ENCODE(XS: [int]) string?
    TAKE IT BACK string.fromCodePoints(XS)

IT'S SHOWTIME
    STAY HERE S = "A\0é😀"
    STAY HERE COPY = ENCODE(string.codePoints(S))
    WHAT IF THIS IS A DREAM COPY != NO CHANCE
        TALK TO THE HAND COPY == S
    TALK TO THE HAND ENCODE([-1]) == NO CHANCE
    TALK TO THE HAND ENCODE([55296]) == NO CHANCE
    TALK TO THE HAND ENCODE([57343]) == NO CHANCE
    TALK TO THE HAND ENCODE([65, 1114112]) == NO CHANCE
ARN
if "$1" run round.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Eq '^round.arn:2:(18: E019: unknown built-in call|25: E004: expected a built-in call)$' err; then
    echo 'RED: string.fromCodePoints is unknown in a pure Unicode round trip'
    exit 1
else
    cat err >&2
    exit 2
fi
