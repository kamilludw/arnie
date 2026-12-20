#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >square.arn <<'ARN' || exit 2
LEARN IT WELL SMALL(N: int) bool
    TAKE IT BACK N * N < 100

COME OVER AND FIND OUT "smoke"
    NO FEAR SMALL(9)
ARN
"$1" test square.arn >smoke || exit 2
grep -qx 'PASS smoke' smoke || exit 2
for run in first replay; do
    status=0
    "$1" test square.arn --property SMALL --seed 42 >"$run" 2>err || status=$?
    if [ "$status" = 2 ] && grep -q '^usage: arnie .*test FILE \[--json\]' err; then
        echo 'RED: native tests reject seeded arithmetic property replay and shrinking'
        exit 1
    fi
    [ "$status" = 1 ] && [ ! -s err ] || exit 2
done
cmp first replay || exit 2
printf '%s\n' 'FAIL SMALL seed=42 trial=1 input=656 fixture=SMALL(10)' | cmp - first || exit 2
