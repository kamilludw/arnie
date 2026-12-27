#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >input.arn <<'ARN'
WHAT THE HELL ARE YOU Token
    Word(string)

DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

LEARN IT WELL first(items: [Token]) string
    REPEAT item in items
        HOW DO I LOOK item
            Word(s)
                TAKE IT BACK s
    TAKE IT BACK "empty"

IT'S SHOWTIME
    STAY HERE words = [Token.Word(string.concat("a", "b")), Token.Word("z")]
    TALK TO THE HAND first(words[0..1])
    TALK TO THE HAND first([])
    TALK TO THE HAND list.length(words[2..2])
    TALK TO THE HAND [mark(4), mark(5)][mark(0)..mark(2)][1]
    LIQUID METAL xs: [string] = []
    REPEAT list.length(xs) < 20000
        xs = list.append(xs, string.fromInt(list.length(xs)))
    STAY HERE old = xs
    REPEAT i, x in xs
        xs = []
        WHAT IF THIS IS A DREAM i < 19999
            GO ON
        TALK TO THE HAND x
        ABORT MISSION
    TALK TO THE HAND list.append(old, "end")[20000]
    TALK TO THE HAND list.append(old, "other")[20000]
    TALK TO THE HAND list.length(xs)
ARN
"$a" fmt input.arn --stdout >formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn >program.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all program.c -o program
./program >out 2>err
printf '%s\n' ab empty 0 4 5 0 2 5 19999 end other 0 | cmp - out
grep -Eq '^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 ' err
for e in '[1][-1]' '[1][1]' '[1][1..0]' '[1][0..2]'; do
    printf "IT'S SHOWTIME\n    STAY HERE _ = %s\n" "$e" >bad.arn
    "$a" run bad.arn 2>err && exit 1
    grep -qx 'line 2: list range out of bounds' err
done
for e in '[]' '[1, "x"]' '[1][NEGATIVE]' 'list.append([1], "x")' '[1][0..]' '1[0]' '[1] == [NEGATIVE]' '[{1: 2}] == [{1: 2}]'; do
    printf "IT'S SHOWTIME\n    STAY HERE _ = %s\n" "$e" >bad.arn
    "$a" check bad.arn 2>err && exit 1
    grep -Eq 'E0(04|05|10):' err
done
cat >bad.arn <<'ARN'
IT'S SHOWTIME
    REPEAT x in [1]
        TALK TO THE HAND x
    TALK TO THE HAND x
ARN
"$a" check bad.arn 2>err && exit 1
grep -q 'E007: unknown local' err
cat >names.arn <<'ARN'
LEARN IT WELL grow(list: [int]) [int]
    TAKE IT BACK list.append(list, list.length(list))

IT'S SHOWTIME
    REPEAT x in [1, 2]
        TALK TO THE HAND grow([x])[1]
ARN
"$a" fmt names.arn --check
"$a" run names.arn >out
printf '1\n1\n' | cmp - out
cat >tail.arn <<'ARN'
LEARN IT WELL grow(xs: [int], n: int) [int]
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK xs
    TAKE IT BACK grow(list.append(xs, n), n - 1)

IT'S SHOWTIME
    STAY HERE xs = grow([], 100000)
    TALK TO THE HAND xs[99999]
    TALK TO THE HAND xs[0]
ARN
"$a" fmt tail.arn --check
"$a" emit-c tail.arn >tail.c
grep -q 'goto restart' tail.c
cc -std=c17 -fsanitize=address,undefined -fno-sanitize-recover=all tail.c -o tail
./tail >out
printf '1\n100000\n' | cmp - out
cat >bounds.arn <<'ARN'
COME OVER AND FIND OUT "bounds"
    STAY HERE _ = [7][1]
ARN
"$a" test bounds.arn --json >out && exit 1
grep -Fq '"message":"list range out of bounds","line":2,"column":19,"start":50,"end":56' out

# The first append fills the only slot and reads its own source through growth.
# Discarding a longer branch leaves one owner with a shorter visible prefix.
cat >reuse.arn <<'ARN'
IT'S SHOWTIME
    LIQUID METAL xs = [string.concat("a", "b")]
    xs = list.append(xs, xs[0])
    STAY HERE _ = list.append(xs, string.concat("c", "d"))
    xs = list.append(xs, string.concat("e", "f"))
    REPEAT x in xs
        TALK TO THE HAND x
ARN
"$a" fmt reuse.arn --check
"$a" emit-c reuse.arn >reuse.c
cc -std=c17 -fsanitize=address,undefined -fno-sanitize-recover=all reuse.c -o reuse
./reuse >out 2>err
printf 'ab\nab\nef\n' | cmp - out
test ! -s err
