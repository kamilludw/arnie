#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS CLOCK
    WALL: int
    TICK: int

IT'S SHOWTIME
    STAY HERE DATE = time.parse("2024-03-01T00:30:00+01:00")
    WHAT IF THIS IS A DREAM DATE != NO CHANCE
        STAY HERE UTC = time.format(DATE)
        WHAT IF THIS IS A DREAM UTC != NO CHANCE
            TALK TO THE HAND UTC
    TALK TO THE HAND time.parse("1900-02-29T00:00:00Z") == NO CHANCE
    STAY HERE START = CLOCK(WALL = 500, TICK = 10)
    STAY HERE NOW = CLOCK(WALL = 400, TICK = 15)
    TALK TO THE HAND NOW.WALL < START.WALL
    STAY HERE AGE = time.elapsed(START.TICK, NOW.TICK)
    WHAT IF THIS IS A DREAM AGE != NO CHANCE
        TALK TO THE HAND AGE >= 5
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:6:.*E004: expected SCREAMING_SNAKE_CASE, try TIME' err; then
        echo 'RED: time.parse rejected before leap-day normalization and timer expiry'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
printf '%s\n' 2024-02-29T23:30:00.000Z AFFIRMATIVE AFFIRMATIVE AFFIRMATIVE >expected || exit 2
test ! -s err && cmp expected out || exit 2
