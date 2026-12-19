#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL PROBE(X: int) int
    TAKE IT BACK X

IT'S SHOWTIME
    STAY HERE XS = [32, 31, 21, 22, 11]
    STAY HERE YS = XS.sortby((X: int) int => X / 10)
    REPEAT X in YS
        TALK TO THE HAND X
    REPEAT X in XS
        TALK TO THE HAND X
    TALK TO THE HAND YS.lowerbound(2, (X: int) int => X / 10)
    LIQUID METAL A: [int] = []
    TALK TO THE HAND A.sortby(PROBE).lowerbound(0, PROBE)
    REPEAT list.length(A) < 4096
        A = list.append(A, 4096 - list.length(A))
    STAY HERE B = A.sortby((X: int) int => X)
    REPEAT I, X in B
        WHAT IF THIS IS A DREAM X != I + 1 || A[I] != 4096 - I
            TALK TO THE HAND I
    TALK TO THE HAND B.lowerbound(0, PROBE)
    TALK TO THE HAND B.lowerbound(4097, PROBE)
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:6:.*E004: expected list operation' err; then
        echo 'RED: list.sortby rejected before stable ordering and lower-bound checks'
        exit 1
    fi
    exit 2
}
# Instrument only PROBE. The two nonempty searches need 13 and 12 comparisons.
sed '/^static int64_t fn0(int64_t v.*) {$/s/$/ puts("probe");/' main.c >count.c || exit 2
cc -std=c17 count.c -o count || exit 2
./count >out 2>err || exit 2
[ ! -s err ] || exit 2
{
    printf '%s\n' 11 21 22 32 31 32 31 21 22 11 1 0
    i=0
    while [ "$i" -lt 13 ]; do echo probe; i=$((i+1)); done
    echo 0
    i=0
    while [ "$i" -lt 12 ]; do echo probe; i=$((i+1)); done
    echo 4096
} >expected
cmp expected out || exit 2
"$1" fmt main.arn --check || exit 2
