#!/bin/sh
set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >main.arn <<'ARN'
WHAT'S IN THIS GROUP
    ITEMS: {string}

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat("", S)

LEARN IT WELL MERGE(A: {string}, B: {string}) {string}
    TAKE IT BACK set.union(A, B)

IT'S SHOWTIME
    STAY HERE G = GROUP(ITEMS = MERGE({MARK("a"), MARK("i"), MARK("a")}, {MARK("b")}))
    LIQUID METAL COPY = set.add(G.ITEMS, MARK(""))
    REPEAT X in COPY
        COPY = set.delete(COPY, X)
        TALK TO THE HAND X
    TALK TO THE HAND set.length(COPY)
    TALK TO THE HAND set.contains(G.ITEMS, "")
    TALK TO THE HAND set.length(set.intersection(G.ITEMS, {}))
    TALK TO THE HAND set.length(set.difference(G.ITEMS, G.ITEMS))
    TALK TO THE HAND set.length({NEGATIVE, AFFIRMATIVE, NEGATIVE})
    TALK TO THE HAND set.length({-9223372036854775808, 9223372036854775807})
    TALK TO THE HAND set.contains({bytes.fromInt(0)}, bytes.fromInt(0))
ARN
"$1" fmt main.arn --stdout >formatted.arn
"$1" fmt formatted.arn --check
"$1" emit-c formatted.arn >program.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all program.c -o program
./program >out 2>err
grep -q ' live=0 live_bytes=0 ' err
printf '%s\n' a i a b '' a i b '' 0 NEGATIVE 0 0 2 2 AFFIRMATIVE | cmp - out
compiler=$1
reject() {
    printf "IT'S SHOWTIME\n    %s\n" "$2" >bad.arn
    if "$compiler" check bad.arn 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
reject E010 'TALK TO THE HAND set.length({1, NEGATIVE})'
reject E010 'TALK TO THE HAND set.contains({1}, "x")'
reject E010 'TALK TO THE HAND set.length(set.union({1}, {"x"}))'
reject E010 'TALK TO THE HAND map.length({1})'
reject E010 'TALK TO THE HAND set.length({"x": 1})'
reject E010 'TALK TO THE HAND {1}[0]'
reject E010 'TALK TO THE HAND set.length({[1]})'
reject E010 'TALK TO THE HAND set.length({})'
reject E017 'STAY HERE BAD: {int?} = {}'
reject E021 'TALK TO THE HAND set.contains({1})'
reject E005 'TALK TO THE HAND set.length({1 2})'
reject E021 'TALK TO THE HAND set.length(set.length add({1}, 2))'
