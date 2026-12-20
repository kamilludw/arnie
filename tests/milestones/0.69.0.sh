#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL CHECK() bool
    STAY HERE POOL, OPEN = ioSqlPool(":memory:", 1)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE A, FIRST = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DB, START = ioSqlCheckout(A)
    WHAT IF THIS IS A DREAM START != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "create table t(i integer primary key)")
    STAY HERE BEGIN = ioSqlExec(DB, "begin")
    STAY HERE ADD = ioSqlExec(DB, "insert into t values(1)")
    STAY HERE BAD = ioSqlExec(DB, "insert into t values(1)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE || BEGIN != NO CHANCE || ADD != NO CHANCE || BAD == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE B, SECOND = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE C, THIRD = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM THIRD != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE D, FOURTH = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM FOURTH != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE WAIT, FULL = ioSqlCheckout(B)
    WHAT IF THIS IS A DREAM FULL != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CANCEL = ioClose(C)
    STAY HERE RELEASE = ioClose(DB)
    STAY HERE LATER, QUEUED = ioSqlCheckout(D)
    WHAT IF THIS IS A DREAM QUEUED != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM WAIT != 0 || LATER != 0 || CANCEL != NO CHANCE || RELEASE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE NEXT, READY = ioSqlCheckout(B)
    WHAT IF THIS IS A DREAM READY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE AGAIN = ioSqlExec(NEXT, "insert into t values(1)")
    STAY HERE END = ioClose(NEXT)
    STAY HERE LAST, FINAL = ioSqlCheckout(D)
    WHAT IF THIS IS A DREAM FINAL != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DONE = ioClose(LAST)
    STAY HERE CLOSED = ioClose(POOL)
    TAKE IT BACK AGAIN == NO CHANCE && END == NO CHANCE && DONE == NO CHANCE && CLOSED == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND CHECK()
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:28: E004: expected SCREAMING_SNAKE_CASE, try IO_SQL_POOL' err; then
        echo 'RED: ioSqlPool rejected before FIFO cancellation and rollback on release'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 main.c -lsqlite3 -o main || exit 2
./main >actual || exit 2
printf 'AFFIRMATIVE\n' >expected || exit 2
diff -u expected actual || exit 2
