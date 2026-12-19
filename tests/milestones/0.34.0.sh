#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE INVOICE = int.parseDecimal("10.10", 2)
    WHAT IF THIS IS A DREAM INVOICE != NO CHANCE
        STAY HERE TAX = int.roundDecimal(INVOICE * 5, 4, 2)
        STAY HERE CREDIT = int.roundDecimal(-INVOICE * 5, 4, 2)
        WHAT IF THIS IS A DREAM TAX != NO CHANCE
            TALK TO THE HAND TAX
        WHAT IF THIS IS A DREAM CREDIT != NO CHANCE
            TALK TO THE HAND CREDIT
    STAY HERE LARGE = int.parseDecimal("90071992547409.93", 2)
    WHAT IF THIS IS A DREAM LARGE != NO CHANCE
        TALK TO THE HAND LARGE
    TALK TO THE HAND int.parseDecimal("0.005", 2) == NO CHANCE
    TALK TO THE HAND int.rescaleExact(505, 3, 2) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: int.parseDecimal rejected before exact invoice and tax rounding checks'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '%s\n' 51 -51 9007199254740993 AFFIRMATIVE AFFIRMATIVE >expected || exit 2
cmp expected out || exit 2
"$1" fmt main.arn --check || exit 2
