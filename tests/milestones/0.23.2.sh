#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
status=0
"$a" --build-info >"$d/out" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/out" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: compiler rejects --build-info'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -Ex 'driver=(arnie|c) scanner=(arnie|c) checker=(arnie|c) emitter=(arnie|c)' "$d/out" >"$d/line" || exit 2
[ "$(wc -l <"$d/line")" -eq 1 ] && cmp "$d/line" "$d/out" || exit 2
"$a" --build-info >"$d/repeat" 2>"$d/err" || exit 2
[ ! -s "$d/err" ] && cmp "$d/repeat" "$d/out" || exit 2
"$a" --build-info extra >"$d/out" 2>"$d/err" || status=$?
[ "$status" = 2 ] && [ ! -s "$d/out" ] && grep -q '^usage: arnie ' "$d/err" || exit 2
