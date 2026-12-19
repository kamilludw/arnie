#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE ROOT = float.sqrt(-0.0)
    WHAT IF THIS IS A DREAM ROOT != NO CHANCE
        TALK TO THE HAND ROOT
    TALK TO THE HAND float.sqrt(-1.0) == NO CHANCE
    TALK TO THE HAND float.round(-2.5)
    TALK TO THE HAND float.round(-0.25)
    TALK TO THE HAND float.fromIntExact(9007199254740993) == NO CHANCE
    STAY HERE LIMIT = int.fromFloatExact(-9223372036854775808.0)
    WHAT IF THIS IS A DREAM LIMIT != NO CHANCE
        TALK TO THE HAND LIMIT
    TALK TO THE HAND int.fromFloatExact(9223372036854775808.0) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: float.sqrt rejected before signed-zero and exact conversion checks'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '%s\n' -0 AFFIRMATIVE -3 -0 AFFIRMATIVE -9223372036854775808 AFFIRMATIVE >expected || exit 2
cmp expected out || exit 2
"$1" fmt main.arn --check || exit 2
