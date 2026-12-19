#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
compiler=$1
cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL SUM(A: int, X: int) int
    TAKE IT BACK A + X

LEARN IT WELL TOTAL(XS: [int]) int
    TAKE IT BACK XS.filter((X: int) bool => X >= 0).map((X: int) int => X).fold(7, SUM)

IT'S SHOWTIME
    LIQUID METAL ITEMS: [int] = []
    TALK TO THE HAND TOTAL(ITEMS)
    REPEAT list.length(ITEMS) < 100000
        ITEMS = list.append(ITEMS, list.length(ITEMS))
    TALK TO THE HAND TOTAL(ITEMS)
    TALK TO THE HAND ITEMS[99999]
ARN
measure() {
    "$compiler" fmt "$d/main.arn" --check || exit 2
    "$compiler" emit-c "$d/main.arn" >"$d/main.c" || exit 2
    cc -std=c17 -DARNIE_LIST_STATS "$d/main.c" -o "$d/main" || exit 2
    "$d/main" >"$d/out" 2>"$d/err" || exit 2
    printf '7\n4999950007\n99999\n' | cmp - "$d/out" || exit 2
    loops=$(grep -c '^for(int64_t v.*\.length' "$d/main.c") || exit 2
    changes=$(sed -n 's/^LIST copied_bytes=0 capacity_changes=//p' "$d/err")
    echo "$loops loops, $changes capacity changes"
}
measure
chain="$loops/$changes"
sed '/TAKE IT BACK XS.filter/c\
    STAY HERE KEPT = XS.filter((X: int) bool => X >= 0)\
    STAY HERE COPIED = KEPT.map((X: int) int => X)\
    TAKE IT BACK COPIED.fold(7, SUM)
' "$d/main.arn" >"$d/split" && mv "$d/split" "$d/main.arn" || exit 2
measure
[ "$loops/$changes" = 3/51 ] || exit 2

# A later divide by zero on item one must not mask overflow on item two.
for style in chain split; do
    cat >"$d/main.arn" <<'ARN' || exit 2
LEARN IT WELL INC(X: int) int
    TAKE IT BACK X + 1

LEARN IT WELL STEP(A: int, X: int) int
    TAKE IT BACK A + 1 / (X - 1)

IT'S SHOWTIME
    STAY HERE XS = [0, 9223372036854775807]
ARN
    if [ "$style" = chain ]; then
        echo '    TALK TO THE HAND XS.filter((X: int) bool => X >= 0).map(INC).fold(0, STEP)' >>"$d/main.arn" || exit 2
    else
        echo '    STAY HERE YS = XS.filter((X: int) bool => X >= 0).map(INC)' >>"$d/main.arn" || exit 2
        echo '    TALK TO THE HAND YS.fold(0, STEP)' >>"$d/main.arn" || exit 2
    fi
    rc=0
    "$compiler" run "$d/main.arn" >"$d/out" 2>"$d/err" || rc=$?
    [ "$rc" = 1 ] && [ ! -s "$d/out" ] && grep -Fxq 'line 2: integer overflow' "$d/err" || exit 2
done
cat >"$d/main.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE KEEP = string.concat("ab", "c")
    STAY HERE WORDS = [KEEP, "no"].map((X: string) string => X).filter((X: string) bool => X == KEEP).map((X: string) string => string.concat(X, KEEP))
    TALK TO THE HAND WORDS[0]
    TALK TO THE HAND list.length(WORDS)
ARN
"$compiler" emit-c "$d/main.arn" >"$d/main.c" || exit 2
cc -std=c17 -DARNIE_ARC_STATS "$d/main.c" -o "$d/main" || exit 2
"$d/main" >"$d/out" 2>"$d/err" || exit 2
printf 'abcabc\n1\n' | cmp - "$d/out" || exit 2
grep -q ' live=0 live_bytes=0 ' "$d/err" || exit 2
managed=$(grep -c '^for(int64_t v.*\.length' "$d/main.c") || exit 2
if [ "$chain" = 3/51 ]; then
    echo 'RED: chained stages still require three traversals and 51 list capacity changes'
    exit 1
fi
[ "$chain" = 1/17 ] || exit 2
[ "$managed" = 1 ] || exit 2
