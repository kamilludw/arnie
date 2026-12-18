#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
for unit in scanner driver; do
    mode=emit-c
    [ "$unit" != driver ] || mode=driver-c
    build/bootstrap "$mode" "src/$unit.arn" > "$d/ref.c" || exit 2
    expected="$d/ref.c"
    if [ "$("$a" --build-info 2>/dev/null)" = 'driver=arnie scanner=arnie checker=arnie emitter=arnie' ]; then
        build/mixed "$mode" "src/$unit.arn" > "$d/mixed.c" 2>"$d/log" &&
            [ ! -s "$d/log" ] && cmp "$d/ref.c" "$d/mixed.c" || exit 2
        expected="seed/$unit.c"
    fi
    status=0
    "$a" "$mode" "src/$unit.arn" > "$d/out.c" 2>"$d/log" || status=$?
    if [ "$mode" = driver-c ] && [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/log"; then
        echo 'RED: released compiler cannot emit its own driver with driver-c'
        exit 1
    fi
    [ "$status" = 0 ] && [ ! -s "$d/log" ] && [ -s "$d/out.c" ] &&
        cmp "$expected" "$d/out.c" || exit 2
done
status=0
"$a" emit-c src/driver.arn > "$d/out.c" 2>"$d/log" || status=$?
[ "$status" = 1 ] && [ ! -s "$d/out.c" ] && grep -q 'driver' "$d/log" || exit 2
