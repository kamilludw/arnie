#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE S, FIRST = ioNativeSign(-42)
    WHAT IF THIS IS A DREAM FIRST == NO CHANCE
        TALK TO THE HAND S
    STAY HERE DATA = bytes.concat(bytes.fromInt(0), bytes.fromInt(255))
    STAY HERE N, SECOND = ioNativeCount(DATA, 0)
    WHAT IF THIS IS A DREAM SECOND == NO CHANCE
        TALK TO THE HAND N
    STAY HERE B, THIRD = ioNativeAt(DATA, 1)
    WHAT IF THIS IS A DREAM THIRD == NO CHANCE
        TALK TO THE HAND B
    STAY HERE _, LAST = ioNativeAt(DATA, 2)
    WHAT IF THIS IS A DREAM LAST != NO CHANCE
        TALK TO THE HAND "past end"
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fxq 'red.arn:2:26: E004: expected SCREAMING_SNAKE_CASE, try IO_NATIVE_SIGN' err; then
    echo 'RED: ioNativeSign is unavailable as a host call'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '%s\n' -1 1 255 'past end' | cmp - out || exit 2
