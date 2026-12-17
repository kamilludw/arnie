#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
mkdir "$d/lib" || exit 2
cat >"$d/lib/api.arn" <<'ARN' || exit 2
## Increment the argument.
TURN IT ON LEARN IT WELL inc(x: int) int
    TAKE IT BACK x + 1
ARN
cat >"$d/main.arn" <<'ARN' || exit 2
I HAVE DETAILED FILES lib

IT'S SHOWTIME
    TALK TO THE HAND lib.inc(41)
ARN
status=0
"$a" emit-ir "$d/main.arn" >"$d/out.c" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && [ ! -s "$d/out.c" ] && grep -qx 'ir requires one source file' "$d/err"; then
    echo 'RED: emit-ir rejects the checked two-file call to lib.inc'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/out.c" || exit 2
cc -std=c17 "$d/out.c" -o "$d/run" || exit 2
"$d/run" >"$d/out" || exit 2
printf '42\n' | cmp - "$d/out" || exit 2
