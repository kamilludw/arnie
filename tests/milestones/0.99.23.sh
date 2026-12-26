#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE t(n UNIQUE)") == NO CHANCE
        STAY HERE DUP = ioSqlExec(DB, "INSERT INTO t VALUES(1), (1)")
        WHAT IF THIS IS A DREAM DUP != NO CHANCE
            TALK TO THE HAND DUP == IoError.Write
            STAY HERE KIND, ERR = ioSqlConstraint(DB)
            WHAT IF THIS IS A DREAM ERR == NO CHANCE
                TALK TO THE HAND KIND
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:8:35: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_CONSTRAINT' err; then
    echo 'RED: a duplicate write has no queryable constraint kind'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'AFFIRMATIVE\nAFFIRMATIVE\nunique\n' | cmp - out || exit 2
