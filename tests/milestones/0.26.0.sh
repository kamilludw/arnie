#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
DO IT LEARN IT WELL APPLY(F: DO IT(int) => int, X: int) int
    TAKE IT BACK F(X)

DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X + 1

IT'S SHOWTIME
    TALK TO THE HAND APPLY(TRACE, 41)
ARN
printf '41\n42\n' >"$d/expected" || exit 2
rc=0
"$1" run "$d/main.arn" >"$d/out" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:1:32: E017: unknown record type" "$d/err"; then
    echo 'RED: DO IT on the callback type is parsed as an unknown record'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && [ ! -s "$d/err" ] && cmp "$d/expected" "$d/out" || exit 2
