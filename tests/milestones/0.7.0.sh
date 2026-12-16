#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > pair.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Problem
    Missing

LEARN IT WELL fetch(ok: bool) (int, Problem?)
    WHAT IF THIS IS A DREAM ok
        TAKE IT BACK 42, NO CHANCE
    TAKE IT BACK 0, Problem.Missing

LEARN IT WELL answer(ok: bool) int
    STAY HERE data, err = fetch(ok)
    WHAT IF THIS IS A DREAM err != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK data

IT'S SHOWTIME
    TALK TO THE HAND answer(AFFIRMATIVE)
    TALK TO THE HAND answer(NEGATIVE)
ARN
"$a" check pair.arn 2>err
status=$?
cat err >&2
if [ "$status" = 1 ] && grep -Fq 'E017: declare an explicit result type' err; then
    echo 'RED: typed error pair rejected at result signature'
    exit 1
fi
[ "$status" = 0 ] || exit 2
"$a" run pair.arn >out || exit 2
printf '42\n-1\n' | cmp - out || exit 2
