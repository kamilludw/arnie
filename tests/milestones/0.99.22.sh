#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpenWith(":memory:", AFFIRMATIVE, 0, NEGATIVE)
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE parent(id INTEGER PRIMARY KEY)") == NO CHANCE
        TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE child(id REFERENCES parent)") == NO CHANCE
        STAY HERE ERR = ioSqlExec(DB, "INSERT INTO child VALUES(1)")
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND ERR == IoError.Write
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:26: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_OPEN_WITH' err; then
    echo 'RED: ioSqlOpenWith is unavailable to enforce parent references'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'AFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' | cmp - out || exit 2
