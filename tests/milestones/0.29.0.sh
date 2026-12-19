#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL EVEN(X: int) bool
    TAKE IT BACK X % 2 == 0

LEARN IT WELL SUM(A: int, X: int) int
    TAKE IT BACK A + X

LEARN IT WELL CHECK_LIST(N: int) bool
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < N
        XS = list.append(XS, list.length(XS))
    LIQUID METAL EXPECTED = 7
    REPEAT X in XS
        WHAT IF THIS IS A DREAM EVEN(X)
            EXPECTED += X + 1
    STAY HERE ACTUAL = XS.filter(EVEN).map((X: int) int => X + 1).fold(7, SUM)
    TAKE IT BACK ACTUAL == EXPECTED && list.length(XS) == N

IT'S SHOWTIME
    TALK TO THE HAND CHECK_LIST(0)
    TALK TO THE HAND CHECK_LIST(1)
    TALK TO THE HAND CHECK_LIST(100000)
    STAY HERE PREFIX = string.concat("p", ":")
    STAY HERE WORDS = [3, 2, 1].map((X: int) string => string.concat(PREFIX, "{X}"))
    TALK TO THE HAND WORDS.fold("", (A: string, X: string) string => string.concat(A, X))
ARN
rc=0
"$1" emit-c "$d/main.arn" >"$d/main.c" 2>"$d/err" || rc=$?
if [ "$rc" = 1 ] && grep -Fxq "$d/main.arn:15:27: E004: expected SCREAMING_SNAKE_CASE, try FILTER" "$d/err"; then
    echo 'RED: list filter rejected before map and fold'
    exit 1
fi
cat "$d/err" >&2
[ "$rc" = 0 ] && [ ! -s "$d/err" ] || exit 2
cc -std=c17 -DARNIE_ARC_STATS "$d/main.c" -o "$d/main" || exit 2
"$d/main" >"$d/out" 2>"$d/err" || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\np:3p:2p:1\n' | cmp - "$d/out" || exit 2
grep -q ' live=0 live_bytes=0 ' "$d/err" || exit 2
"$1" fmt "$d/main.arn" --check || exit 2
cat >"$d/main.arn" <<'ARN' || exit 2
DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    TALK TO THE HAND [1].map(TRACE)[0]
ARN
rc=0
"$1" check "$d/main.arn" 2>"$d/err" || rc=$?
[ "$rc" = 1 ] && grep -q 'E018: callback effect mismatch' "$d/err" || exit 2
