#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
status=0
"$a" driver-project-ir src/driver.arn >"$d/driver.c" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/driver.c" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: driver-project-ir cannot translate the full private driver'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/driver.c" || exit 2
grep -q 'driverPeek(' "$d/driver.c" || exit 2
cc -std=c17 -include src/native.h -Dmain=arnie_driver -c "$d/driver.c" -o "$d/driver.o" || exit 2
