#!/bin/sh
set -eu
compiler=$1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cat >loops.arn <<'ARN'
DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "!")

LEARN IT WELL FIRST(ITEMS: [string]) string
    REPEAT _, ITEM in ITEMS
        TAKE IT BACK ITEM
    TAKE IT BACK "empty"

IT'S SHOWTIME
    LIQUID METAL ITEMS = [MARK("a"), MARK("b")]
    REPEAT _, ITEM in ITEMS
        ITEMS = []
        REPEAT _ in [1, 2]
            TALK TO THE HAND ITEM
        GO ON
    REPEAT _, _ in ITEMS
        TALK TO THE HAND "unexpected"
    REPEAT _, _ in [MARK("c"), MARK("d")]
        TALK TO THE HAND "tick"
    STAY HERE PAIRS = {MARK("k"): MARK("v")}
    REPEAT KEY, _ in PAIRS
        TALK TO THE HAND KEY
    REPEAT _, VALUE in PAIRS
        TALK TO THE HAND VALUE
    REPEAT _, _ in PAIRS
        TALK TO THE HAND "pair"
    REPEAT _ in PAIRS
        TALK TO THE HAND "value"
    REPEAT I, _ in {"a", "a", "b"}
        TALK TO THE HAND I
    REPEAT _, ITEM in {"x", "y"}
        TALK TO THE HAND ITEM
        ABORT MISSION
    TALK TO THE HAND FIRST([MARK("z")])
ARN
"$compiler" fmt loops.arn
cp loops.arn once
"$compiler" fmt loops.arn
cmp once loops.arn
"$compiler" fmt loops.arn --check
"$compiler" emit-c loops.arn >loops.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all loops.c -o loops
./loops >out 2>err
grep -Eq '^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 ' err
printf 'a\nb\na!\na!\nb!\nb!\nc\nd\ntick\ntick\nk\nv\nk!\nv!\npair\nvalue\n0\n1\nx\nz\nz!\n' | cmp - out

reject() {
    printf "IT'S SHOWTIME\n    REPEAT %s\n        TALK TO THE HAND %s\n" "$1" "$2" >bad.arn
    status=0
    "$compiler" check bad.arn >out 2>err || status=$?
    [ "$status" = 1 ] && [ ! -s out ] && grep -Fq "$3" err || { cat err >&2; exit 1; }
}
reject '_ in [1]' '_' '3:26: E004:'
reject '_, _ in [1]' '_' '3:26: E004:'
reject 'I, _ in [1]' '0' '2:12: E014: unused local'
reject '_, X in [1]' '0' '2:15: E014: unused local'
reject '_, x in [1]' 'x' 'E004: expected SCREAMING_SNAKE_CASE'
reject '_BAD, _ in [1]' '0' 'E004:'
reject '_, _ in 1' '0' 'E010:'
reject '_, X: int in [1]' 'X' 'E003:'
reject '_, _, _ in [1]' '0' 'E003:'
