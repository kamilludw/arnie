#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >order.arn <<'ARN' || exit 2
LEARN IT WELL KEY(X: string) string
    WHAT IF THIS IS A DREAM X == "z"
        TAKE IT BACK "a\0b"
    TAKE IT BACK X

IT'S SHOWTIME
    TALK TO THE HAND "a" < "a\0b"
    TALK TO THE HAND "a\0b" < "a\0c"
    TALK TO THE HAND "a" < "a\0c"
    TALK TO THE HAND "猫" > "é"
    TALK TO THE HAND "猫" <= string.concat("", "猫")
    TALK TO THE HAND "" >= ""
    STAY HERE XS = ["猫", "z", "a\0b", "a", "é"].sortby(KEY)
    TALK TO THE HAND XS[1]
    TALK TO THE HAND XS.lowerbound("a\0b", KEY)
ARN
if "$1" run order.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE z 1 | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -qx 'order.arn:7:22: E010: incompatible comparison' err && grep -qx 'expected int, received string' err; then
    echo 'RED: string prefix comparison rejected before stable string sorting'
    exit 1
else
    cat err >&2
    exit 2
fi
