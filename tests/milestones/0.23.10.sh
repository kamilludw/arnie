#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE data, err = ioRead("sample")
    WHAT IF THIS IS A DREAM err == NO CHANCE
        TALK TO THE HAND bytes.at(data, 0)
ARN
status=0
"$a" emit-ir "$d/main.arn" >"$d/out.c" 2>"$d/err" || status=$?
if [ "$status" = 1 ] && [ ! -s "$d/out.c" ] && grep -Fxq "$d/main.arn at byte 0: unsupported IR body IT'S SHOWTIME" "$d/err"; then
    echo 'RED: emit-ir rejects a file read'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/out.c" || exit 2
cc -std=c17 "$d/out.c" -o "$d/run" || exit 2
(cd "$d" && printf "*" >sample && ./run) >"$d/out" || exit 2
printf '42\n' | cmp - "$d/out" || exit 2
