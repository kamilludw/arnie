#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL CLOCK() int
    TALK TO THE HAND "tick"
    TAKE IT BACK 42

DO IT LEARN IT WELL WRITE(LINE: string) bool
    STAY HERE ERR = ioStdout(bytes.encode(LINE))
    TAKE IT BACK ERR == NO CHANCE

DO IT LEARN IT WELL FAIL(_: string) bool
    TALK TO THE HAND "failed"
    TAKE IT BACK NEGATIVE

IT'S SHOWTIME
    STAY HERE OK = ioLog("info", "info", CLOCK, WRITE, "ready", "id", -1, "ok", AFFIRMATIVE, "user", "Ada")
    TALK TO THE HAND OK == NO CHANCE
    STAY HERE SKIP = ioLog("info", "debug", CLOCK, FAIL, "hidden")
    TALK TO THE HAND SKIP == NO CHANCE
    STAY HERE ERR = ioLog("info", "error", CLOCK, FAIL, "stop")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Write
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:14:20: E004: expected SCREAMING_SNAKE_CASE, try IO_LOG' err; then
        echo 'RED: ioLog with a fixed clock and checked sinks is rejected'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS main.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
cat >expected <<'OUT' || exit 2
tick
{"time":42,"level":"info","message":"ready","fields":{"id":-1,"ok":true,"user":"Ada"}}
AFFIRMATIVE
AFFIRMATIVE
tick
failed
AFFIRMATIVE
OUT
cmp expected actual || exit 2
