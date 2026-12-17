#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
"$a" --build-info >"$d/info" 2>"$d/log" || exit 2
[ ! -s "$d/log" ] || exit 2
printf '%s\n' 'driver=arnie scanner=arnie checker=c emitter=c' >"$d/mixed" || exit 2
if cmp -s "$d/mixed" "$d/info"; then
    echo 'RED: default still uses the handwritten checker and emitter'
    exit 1
fi
printf '%s\n' 'driver=arnie scanner=arnie checker=arnie emitter=arnie' >"$d/expected" || exit 2
cmp "$d/expected" "$d/info" || exit 2
for unit in scanner driver; do
    mode=emit-c
    [ "$unit" != driver ] || mode=driver-c
    "$a" "$mode" "src/$unit.arn" >"$d/$unit.c" 2>"$d/log" || exit 2
    [ -s "$d/$unit.c" ] && [ ! -s "$d/log" ] || exit 2
    cmp "seed/$unit.c" "$d/$unit.c" || exit 2
done
