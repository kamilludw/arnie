#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpenStrict(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, ERR = ioSqlPrepare(DB, "select \"naem\" from (select 1 as name)")
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND ERR == IoError.Open
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:26: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_OPEN_STRICT' err; then
    echo 'RED: ioSqlOpenStrict is unavailable to reject a misspelled quoted column'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
