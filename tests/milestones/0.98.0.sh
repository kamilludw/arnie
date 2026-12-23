#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >./--report.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE ARG, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ARG
    I GUESS NOT
        TALK TO THE HAND "missing"
ARN
cp ./--report.arn original || exit 2
"$1" build --report.arn -o cli || exit 2
./cli --check >out && printf '%s\n' --check | cmp - out || exit 2
./cli >out && printf 'missing\n' | cmp - out || exit 2
"$1" fmt --stdout --report.arn >out && cmp original out || exit 2
status=0
"$1" fmt --report.arn --stdout >out 2>err || status=$?
if [ "$status" = 2 ] && [ ! -s out ] && grep -q '^usage: arnie ' err; then
    echo 'RED: fmt rejects a leading-double-dash filename before --stdout'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && cmp original out || exit 2
"$1" fmt --report.arn --check >out 2>err && [ ! -s out ] && [ ! -s err ] || exit 2
cmp original ./--report.arn || exit 2
status=0
"$1" fmt --report.arn --unknown >out 2>err || status=$?
[ "$status" = 2 ] && [ ! -s out ] && grep -q '^usage: arnie ' err || exit 2
# When both tokens name flags the first still selects the operation.
cp original ./--stdout || exit 2
"$1" fmt --check --stdout >out 2>err && [ ! -s out ] && [ ! -s err ] || exit 2
