#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
"$a" scanner-ir src/scanner.arn >"$d/s.c" || exit 2
"$a" driver-project-ir src/driver.arn >"$d/d.c" || exit 2
if [ "$("$a" --build-info)" = 'driver=arnie scanner=arnie checker=c emitter=c' ]; then
    "$a" independent-host >"$d/host.c" || exit 2
    cc -std=c17 -Dmain=arnie_tokens -c "$d/s.c" -o "$d/s.o" || exit 2
    cc -std=c17 -include src/native.h -Dmain=arnie_driver -c "$d/d.c" -o "$d/d.o" || exit 2
    cc -std=c17 "$d/host.c" "$d/s.o" "$d/d.o" -o "$d/compiler" || exit 2
    a="$d/compiler"
fi
[ "$("$a" --build-info)" = 'driver=arnie scanner=arnie checker=arnie emitter=arnie' ] || exit 2
status=0
"$a" rebuild-c >"$d/out" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/out" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: independent compiler cannot regenerate both compiler roots with rebuild-c'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
{
    echo '#ifdef ARNIE_SCANNER'
    cat "$d/s.c"
    echo '#else'
    cat "$d/d.c"
    echo '#endif'
} >"$d/ref" || exit 2
cmp "$d/ref" "$d/out" || exit 2
