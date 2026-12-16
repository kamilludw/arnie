#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/a.arn" <<'ARN' || exit 2
LEARN IT WELL pick(a: string, b: string, n: int) string
    STAY HERE copy = a
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK copy
    TAKE IT BACK pick(b, a, n - 1)

IT'S SHOWTIME
    STAY HERE shared = string.concat("a", "b")
    TALK TO THE HAND pick(shared, "other", 3)
    TALK TO THE HAND shared
ARN
"$1" check "$d/a.arn" || exit 2
"$1" ir "$d/a.arn" >"$d/out" 2>"$d/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$d/err"; then
    echo 'RED: no typed IR for early return and tail swap of shared strings'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s "$d/err" ] || exit 2
awk '
/^function pick / { fn=1; next }
/^function / { fn=0 }
fn && /retain copy string/ { kept=1 }
fn && /release copy string/ { drops++ }
fn && /return string/ && kept && drops==1 { early=1 }
fn && /tail pick/ && drops==2 { swap=1 }
END {exit !(early && swap)}
' "$d/out" || exit 2
"$1" ir "$d/a.arn" >"$d/again" && cmp "$d/out" "$d/again" || exit 2
