#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
ref="$PWD/build/bootstrap"
[ -x "$ref" ] || exit 2
mkdir -p "$d/src/syntax" && cp src/syntax/*.arn "$d/src/syntax/" || exit 2
for f in src/scanner.arn src/syntax/*.arn; do
    "$ref" fmt "$f" --stdout > "$d/reference" || exit 2
    "$a" fmt "$f" --stdout > "$d/first" || exit 2
    cmp "$d/reference" "$d/first" || exit 2
    cp "$d/first" "$d/$f" || exit 2
    "$a" fmt "$d/$f" --stdout > "$d/second" && cmp "$d/first" "$d/second" || exit 2
done
printf "IT'S SHOWTIME\n  TALK TO THE HAND missing\n" > "$d/bad.arn" || exit 2
peer=$ref
if [ "$("$a" --build-info 2>/dev/null)" = 'driver=arnie scanner=arnie checker=arnie emitter=arnie' ]; then
    build/mixed parity "$ref" src/scanner.arn "$d/bad.arn" > "$d/report" 2>"$d/log" &&
        [ ! -s "$d/log" ] && grep -qx 'parity: 2 inputs, 0 differences' "$d/report" || exit 2
    python3 tests/emitter_compat.py "$a" "$ref" "$d/bad.arn" || exit 2
    peer="$PWD/build/independent"
fi
status=0
"$a" parity "$peer" src/scanner.arn "$d/bad.arn" > "$d/report" 2>"$d/log" || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/log"; then
    echo 'RED: compiler has no parity command for formatter, artifacts and diagnostic comparisons'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/log" ] &&
    grep -qx 'parity: 2 inputs, 0 differences' "$d/report" || exit 2
