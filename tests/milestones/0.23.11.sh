#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
mkdir "$d/math" || exit 2
cat >"$d/math/lib.arn" <<'ARN' || exit 2
## Increment an integer.
TURN IT ON LEARN IT WELL inc(n: int) int
    TAKE IT BACK n + 1
ARN
cat >"$d/main.arn" <<'ARN' || exit 2
I HAVE DETAILED FILES math
IT'S SHOWTIME
    TALK TO THE HAND math.inc(41)
ARN
status=0
"$a" check-arnie "$d" >"$d/out" 2>"$d/err" || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' "$d/err"; then
    echo 'RED: check-arnie cannot check a project with an imported function'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s "$d/out" ] && [ ! -s "$d/err" ] || exit 2
