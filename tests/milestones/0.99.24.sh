#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE Q, PREP = ioSqlPrepare(DB, "SELECT 1.25")
        WHAT IF THIS IS A DREAM PREP == NO CHANCE
            STAY HERE _, STEP = ioSqlStep(Q)
            WHAT IF THIS IS A DREAM STEP == NO CHANCE
                STAY HERE N, ERR = ioSqlReal(Q, 0)
                WHAT IF THIS IS A DREAM ERR == NO CHANCE
                    TALK TO THE HAND N == 1.25
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:8:36: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_REAL' err; then
    echo 'RED: cannot read a SQLite REAL as a float'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
