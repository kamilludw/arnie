#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL INSERT_TWICE() bool
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioSqlExec(DB, "CREATE TABLE t(n UNIQUE)") != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE S, PREP = ioSqlPrepare(DB, "INSERT INTO t VALUES(?)")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioSqlBindInt(S, 1, 1) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, FIRST = ioSqlStep(S)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioSqlReset(S) != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioSqlBindInt(S, 1, 2) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, SECOND = ioSqlStep(S)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK AFFIRMATIVE

IT'S SHOWTIME
    TALK TO THE HAND INSERT_TWICE()
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
[ ! -s out ] || exit 2
if [ "$status" = 1 ] && grep -Exq 'main\.arn:15:29: (E019: unknown (built-in call|function)|E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_RESET)' err; then
    echo 'RED: ioSqlReset is unknown between two inserts on one statement'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
"$1" run main.arn >out 2>err || exit 2
[ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
