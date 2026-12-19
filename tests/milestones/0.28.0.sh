#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL MAKE(S: string) () => string
    TAKE IT BACK () string => S

IT'S SHOWTIME
    STAY HERE F = MAKE(string.concat("O", "K"))
    STAY HERE G = F
    TALK TO THE HAND F()
    TALK TO THE HAND G()
ARN
rc=0
"$1" emit-c "$d/main.arn" >"$d/main.c" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:1:32: E017: expected int, float, bool, string or bytes" "$d/err"; then
    echo 'RED: callback result type rejected before the closure can escape'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && [ ! -s "$d/err" ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS "$d/main.c" -o "$d/main" || exit 2
"$d/main" >"$d/out" 2>"$d/err" || exit 2
printf 'OK\nOK\n' | cmp - "$d/out" || exit 2
grep -q '^ARC allocations=2 live=0 live_bytes=0 ' "$d/err" || exit 2
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL LOOP(F: () => int) () => int
    TAKE IT BACK () int => F()

IT'S SHOWTIME
    TALK TO THE HAND 0
ARN
rc=0
"$1" check "$d/main.arn" 2>"$d/err" || rc=$?
[ "$rc" = 1 ] && grep -q 'E010: cannot capture a callback' "$d/err" || exit 2
