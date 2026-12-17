#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
mkdir "$d/lib" || exit 2
cat >"$d/lib/api.arn" <<'ARN' || exit 2
## A parcel.
TURN IT ON WHAT'S IN THIS Box
    count: int

## Delivery status.
TURN IT ON WHAT THE HELL ARE YOU Delivery
    Sent(int)
ARN
cat >"$d/main.arn" <<'ARN' || exit 2
I HAVE DETAILED FILES lib

IT'S SHOWTIME
    HOW DO I LOOK lib.Delivery.Sent(lib.Box(count = 42).count)
        Sent(count)
            TALK TO THE HAND count
ARN
status=0
"$a" emit-ir "$d/main.arn" >"$d/out.c" 2>"$d/err" || status=$?
if [ "$status" = 1 ] && [ ! -s "$d/out.c" ] && grep -Fxq "$d/main.arn at byte 27: unsupported IR body IT'S SHOWTIME" "$d/err"; then
    echo 'RED: emit-ir rejects an imported record field in an enum match'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/err" ] || exit 2
grep -q 'block0:' "$d/out.c" || exit 2
cc -std=c17 "$d/out.c" -o "$d/run" || exit 2
"$d/run" >"$d/out" || exit 2
printf '42\n' | cmp - "$d/out" || exit 2
