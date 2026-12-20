#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _, ERR = ioHttpMethod(1)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND "expired"
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_METHOD' err; then
    echo 'RED: ioHttpMethod rejected before request ID validation'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && grep -qx expired out || exit 2
