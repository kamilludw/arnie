#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE OFFSET = time.offsetSeconds(-1, "UTC")
    TALK TO THE HAND OFFSET == NO CHANCE
    WHAT IF THIS IS A DREAM OFFSET != NO CHANCE
        TALK TO THE HAND OFFSET
ARN
"$1" run main.arn >out 2>err || { cat err >&2; exit 2; }
test ! -s err || { cat err >&2; exit 2; }
printf 'AFFIRMATIVE\n' >missing || exit 2
if cmp -s missing out; then
    echo 'RED: UTC offset one millisecond before epoch returned NO CHANCE'
    exit 1
fi
printf 'NEGATIVE\n0\n' >expected || exit 2
cmp expected out || exit 2
