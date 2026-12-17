#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
status=0
"$a" scanner-ir src/scanner.arn >"$d/out.c" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/out.c" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: scanner-ir cannot independently translate src/scanner.arn and its syntax imports'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/out.c" || exit 2
cc -std=c17 "$d/out.c" -o "$d/scanner" || exit 2
printf 'a' >"$d/input" || exit 2
"$d/scanner" "$d/input" >"$d/out" || exit 2
printf 'NAME 0 1\nNL 1 1\nEOF 1 1\n' | cmp - "$d/out" || exit 2
