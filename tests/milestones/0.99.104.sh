#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE ANSWER = STEP(41)
    TALK TO THE HAND ANSWER
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c || exit 2
cc -std=c17 -O0 main.c -o app || exit 2
./app >out 2>err || exit 2
printf '42\n' | cmp - out || exit 2
[ ! -s err ] || exit 2
grep -q '^static int64_t fn0(.*) {$' main.c || exit 2
grep -q '^launchTask(' main.c || exit 2
grep -q '^restart: ;$' main.c || exit 2
if grep -q '^if (stackLow(.*line 1: task stack exhausted' main.c; then
    echo 'RED: the single integer addition in STEP still checks the task stack on every entry'
    exit 1
fi
if grep -q '^if (stackLow(' main.c; then exit 2; fi
