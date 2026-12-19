#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE NY = "America/New_York"
    TALK TO THE HAND time.parseLocal("2024-03-10T02:00:00", NY) == NO CHANCE
    TALK TO THE HAND time.parseLocal("2024-11-03T01:30:00", NY) == NO CHANCE
    STAY HERE INSTANT = time.parseLocal("1970-01-01T05:30:00.123", "Asia/Kolkata")
    WHAT IF THIS IS A DREAM INSTANT != NO CHANCE
        TALK TO THE HAND INSTANT
        STAY HERE OFFSET = time.offsetSeconds(INSTANT, "Asia/Kolkata")
        WHAT IF THIS IS A DREAM OFFSET != NO CHANCE
            TALK TO THE HAND OFFSET
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:3:.*E004: expected a built-in call' err; then
        echo 'RED: time.parseLocal rejected before checking the New York spring gap'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
printf '%s\n' AFFIRMATIVE AFFIRMATIVE 123 19800 >expected || exit 2
for tz in UTC0 JST-9; do
    TZ=$tz ./main >out 2>err || exit 2
    test ! -s err && cmp expected out || exit 2
done
