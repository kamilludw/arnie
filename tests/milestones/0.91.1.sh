#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE OK, ERR = ioMatch("*.arn", "main.arn")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND OK
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:25: E004: expected SCREAMING_SNAKE_CASE, try IO_MATCH' err; then
    echo 'RED: ioMatch is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
