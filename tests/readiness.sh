#!/bin/sh
# Both compiler roots must pass through the Arnie backend before switching.
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for unit in scanner driver; do
    "$1" emit-ir "src/$unit.arn" >"$d/$unit.c"
    test -s "$d/$unit.c"
done
