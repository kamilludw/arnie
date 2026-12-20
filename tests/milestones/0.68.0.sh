#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL CHECK() bool
    STAY HERE DB, OPEN = ioSqlOpen("ledger.db")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "create table ledger(id integer primary key, note text)")
    STAY HERE BEGIN = ioSqlExec(DB, "begin")
    STAY HERE ADD = ioSqlExec(DB, "insert into ledger values(1,'gone')")
    STAY HERE UNDO = ioSqlExec(DB, "rollback")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE || BEGIN != NO CHANCE || ADD != NO CHANCE || UNDO != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE WRITE, PREPARE = ioSqlPrepare(DB, "insert into ledger values(?,?)")
    WHAT IF THIS IS A DREAM PREPARE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE KEY = ioSqlBindInt(WRITE, 1, 1)
    STAY HERE NOTE = ioSqlBindNull(WRITE, 2)
    STAY HERE DONE, ISSUE = ioSqlStep(WRITE)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE END = ioClose(WRITE)
    STAY HERE _, STALE = ioSqlStep(WRITE)
    WHAT IF THIS IS A DREAM STALE == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, BAD = ioSqlPrepare(DB, "select from")
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM KEY != NO CHANCE || NOTE != NO CHANCE || END != NO CHANCE || DONE != 0
        TAKE IT BACK NEGATIVE
    STAY HERE QUERY, ERROR = ioSqlPrepare(DB, "select id,note from ledger")
    WHAT IF THIS IS A DREAM ERROR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ROW, READ = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ID, FIRST = ioSqlInt(QUERY, 0)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE EMPTY, SECOND = ioSqlNull(QUERY, 1)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, WRONG = ioSqlText(QUERY, 1)
    WHAT IF THIS IS A DREAM WRONG == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLOSE = ioClose(QUERY)
    STAY HERE FINISH = ioClose(DB)
    TAKE IT BACK ROW == 1 && ID == 1 && EMPTY == 1 && CLOSE == NO CHANCE && FINISH == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND CHECK()
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:26: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_OPEN' err; then
        echo 'RED: ioSqlOpen rejected before rollback, null conversion and statement closure'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 main.c -lsqlite3 -o main || exit 2
./main >actual || exit 2
printf 'AFFIRMATIVE\n' >expected || exit 2
diff -u expected actual || exit 2
python3 -c 'import sqlite3
with sqlite3.connect("ledger.db") as db:
    assert db.execute("select * from ledger").fetchall() == [(1, None)]' || exit 2
