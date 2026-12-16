#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
status=0
"$a" --build-info >"$d/info" 2>"$d/log" || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/log"; then
    echo 'RED: compiler cannot identify its bootstrap components with --build-info'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/log" ] &&
    grep -qx 'driver=arnie scanner=arnie checker=c emitter=c' "$d/info" || exit 2
for unit in scanner driver; do
    mode=emit-c
    [ "$unit" != driver ] || mode=driver-c
    "$a" "$mode" "src/$unit.arn" >"$d/$unit.c" || exit 2
    cmp "seed/$unit.c" "$d/$unit.c" || exit 2
done
