#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/driver.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND driverMark(42)
ARN
status=0
"$a" driver-ir "$d/driver.arn" >"$d/out.c" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/out.c" ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: driver-ir rejects a minimal driverMark program as usage'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/out.c" || exit 2
echo 'int64_t driverMark(int64_t x) { return x + 1; }' >"$d/host.c" || exit 2
cc -std=c17 -include src/native.h "$d/out.c" "$d/host.c" -o "$d/run" || exit 2
"$d/run" >"$d/out" || exit 2
printf '43\n' | cmp - "$d/out" || exit 2
