#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE Q = priority.push(priority.new(1), 42, 7)
    STAY HERE ID = priority.peek(Q)
    WHAT IF THIS IS A DREAM ID != NO CHANCE
        TALK TO THE HAND ID
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:19: E004: expected SCREAMING_SNAKE_CASE, try PRIORITY' err; then
    echo 'RED: priority.push is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '42\n' | cmp - out || exit 2
