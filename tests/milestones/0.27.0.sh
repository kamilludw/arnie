#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL APPLY(F: (int) => int, X: int) int
    TAKE IT BACK F(X)

IT'S SHOWTIME
    TALK TO THE HAND APPLY((N: int) int => N + 1, 41)
ARN
printf '42\n' >"$d/expected" || exit 2
rc=0
"$1" run "$d/main.arn" >"$d/out" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:5:28: E010: expected a named callback" "$d/err"; then
    echo 'RED: the callback argument rejects an explicitly typed lambda'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && [ ! -s "$d/err" ] && cmp "$d/expected" "$d/out" || exit 2
