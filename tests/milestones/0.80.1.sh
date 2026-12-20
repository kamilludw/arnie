#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >duration.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE MS = time.parseDuration("1h2m3.004s")
    WHAT IF THIS IS A DREAM MS != NO CHANCE
        TALK TO THE HAND MS
ARN
status=0
"$1" run duration.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'duration.arn:2:25: E004: expected a built-in call' err; then
    echo 'RED: time.parseDuration is missing for 1h2m3.004s'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '3723004\n' | cmp - out || exit 2
