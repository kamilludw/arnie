#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL APPLY(F: (int) => int, X: int) int
    TAKE IT BACK F(X)

LEARN IT WELL DOUBLE(X: int) int
    TAKE IT BACK X * 2

IT'S SHOWTIME
    TALK TO THE HAND APPLY(DOUBLE, 21)
ARN
printf '42\n' >"$d/expected" || exit 2
rc=0
"$1" run "$d/main.arn" >"$d/out" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:1:24: E017: expected int, float, bool, string or bytes" "$d/err"; then
    echo 'RED: the checker rejects the callback parameter at (int) => int'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && cmp "$d/expected" "$d/out" || exit 2
