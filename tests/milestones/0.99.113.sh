#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2

cat >checks <<'ARN' || exit 2
DO IT LEARN IT WELL CHECK_NAME(DB: int, STRICT: bool) bool
    STAY HERE _, ERR = ioSqlPrepare(DB, "SELECT \"naem\" FROM (SELECT 1 AS name)")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK STRICT && ERR == IoError.Open
    TAKE IT BACK STRICT == NEGATIVE

DO IT LEARN IT WELL CHECK_PAIR(POOL: int, STRICT: bool) bool
    STAY HERE A, FIRST = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE X, LEFT = ioSqlCheckout(A)
    WHAT IF THIS IS A DREAM LEFT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE B, SECOND = ioSqlRequest(POOL, 10000)
    WHAT IF THIS IS A DREAM SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE Y, RIGHT = ioSqlCheckout(B)
    WHAT IF THIS IS A DREAM RIGHT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE BOTH = CHECK_NAME(X, STRICT) && CHECK_NAME(Y, STRICT)
    STAY HERE ONE = ioClose(X)
    STAY HERE TWO = ioClose(Y)
    TAKE IT BACK BOTH && ONE == NO CHANCE && TWO == NO CHANCE

ARN

# Compare the default lease with the system policy inherited by ioSqlOpen.
cat checks >control.arn || exit 2
cat >>control.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, ERR = ioSqlPrepare(DB, "SELECT \"naem\" FROM (SELECT 1 AS name)")
        LIQUID METAL STRICT = NEGATIVE
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            STRICT = AFFIRMATIVE
            WHAT IF THIS IS A DREAM ERR != IoError.Open
                TALK TO THE HAND "unexpected error"
        TALK TO THE HAND STRICT == NEGATIVE
        STAY HERE POOL, CREATED = ioSqlPool(":memory:", 2)
        WHAT IF THIS IS A DREAM CREATED == NO CHANCE
            TALK TO THE HAND CHECK_PAIR(POOL, STRICT)
    STAY HERE SINGLE, READY = ioSqlOpenStrict(":memory:")
    WHAT IF THIS IS A DREAM READY == NO CHANCE
        TALK TO THE HAND CHECK_NAME(SINGLE, AFFIRMATIVE)
ARN
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' >expected || exit 2
"$1" run control.arn >out || exit 2
case $(head -n 1 out) in
    AFFIRMATIVE) echo "Default quoting accepts the unknown column" ;;
    NEGATIVE) echo "System SQLite already rejects the unknown column" ;;
    *) exit 2 ;;
esac
tail -n +2 out | cmp expected - || exit 2

cat checks >main.arn || exit 2
cat >>main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE POOL, OPEN = ioSqlPoolStrict(":memory:", 2)
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND CHECK_PAIR(POOL, AFFIRMATIVE)
        TALK TO THE HAND CHECK_PAIR(POOL, AFFIRMATIVE)

ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:26:28: E019: unknown built-in call' err; then
    cat err >&2
    echo 'RED: ioSqlPoolStrict is unavailable for simultaneous and repeated leases'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
cmp expected out || exit 2
