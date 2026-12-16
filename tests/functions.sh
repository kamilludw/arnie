#!/bin/sh
set -eu
a=./build/arnie
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/f.arn"

test "$("$a" run examples/functions.arn)" = 'Sum of 1 through 100
5050'
cat > "$file" <<'ARN'
IT'S SHOWTIME
    report(swap(1000001, 4, 8))
    TALK TO THE HAND factorial(5)
    TALK TO THE HAND even(10)
    STAY HERE _ = title(2, 3)
    TALK TO THE HAND title(1, 2)
    TALK TO THE HAND sum(mark(1), mark(2))

LEARN IT WELL swap(n: int, a: int, b: int) int
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK a
    TAKE IT BACK (swap(n - 1, b, a))

LEARN IT WELL title(_: int, _: int) string
    TAKE IT BACK "OK"

LEARN IT WELL factorial(n: int) int
    WHAT IF THIS IS A DREAM n < 2
        TAKE IT BACK 1
    I GUESS NOT
        TAKE IT BACK factorial(n - 1) * n

LEARN IT WELL even(n: int) bool
    TAKE IT BACK n == 0 || odd(n - 1)

LEARN IT WELL odd(n: int) bool
    TAKE IT BACK n != 0 && even(n - 1)

DO IT LEARN IT WELL report(n: int) void
    STAY HERE _ = mark(n)
    TAKE IT BACK

DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

LEARN IT WELL sum(a: int, b: int) int
    LIQUID METAL total = a
    total += b
    TAKE IT BACK total
ARN
"$a" emit-c "$file" > "$tmp/generated.c"
cc -std=c17 -O0 "$tmp/generated.c" -o "$tmp/functions"
test "$("$tmp/functions")" = '8
120
AFFIRMATIVE
OK
1
2
3'
reject() {
    printf "%s\nIT'S SHOWTIME\n    %s\n" "$2" "${3:-TALK TO THE HAND 0}" > "$file"
    if "$a" check "$file" --json 2>"$tmp/err"; then
        echo "unexpected success for $1" >&2
        exit 1
    fi
    grep -q "$1" "$tmp/err" || { cat "$tmp/err"; exit 1; }
}
id='LEARN IT WELL id(x: int) int
    TAKE IT BACK x'
reject E017 'LEARN IT WELL f()
    TAKE IT BACK'
reject E017 'LEARN IT WELL f(x) int
    TAKE IT BACK x'
reject E018 'LEARN IT WELL f() void
    TALK TO THE HAND "oops"
    TAKE IT BACK'
reject E018 'LEARN IT WELL f() int
    TAKE IT BACK 1 + g()
DO IT LEARN IT WELL g() int
    TALK TO THE HAND 1
    TAKE IT BACK 1'
reject E019 '' 'missing()'
reject E020 "$id" 'id(1)'
reject E020 'LEARN IT WELL f() void
    TAKE IT BACK' 'TALK TO THE HAND f()'
reject E021 "$id" 'TALK TO THE HAND id()'
reject E021 "$id" 'TALK TO THE HAND id(1, 2)'
reject E010 "$id" 'TALK TO THE HAND id(NEGATIVE)'
reject E022 '' 'TAKE IT BACK'
reject E022 'LEARN IT WELL f() void
    TAKE IT BACK 3'
reject E022 'LEARN IT WELL f() int
    TAKE IT BACK'
reject E022 'LEARN IT WELL f() int
    TAKE IT BACK NEGATIVE'
reject E022 'LEARN IT WELL f(x: bool) int
    WHAT IF THIS IS A DREAM x
        TAKE IT BACK 1'
reject E022 'DO IT LEARN IT WELL f() void
    TALK TO THE HAND "hi"'
reject E022 'LEARN IT WELL f() int
    REPEAT
        ABORT MISSION'
reject E023 'DO IT LEARN IT WELL f() int
    TAKE IT BACK f()'
reject E009 "$id
$id"
reject E009 'LEARN IT WELL f(x: int, x: int) int
    TAKE IT BACK x'
reject E009 "$id" 'STAY HERE id = 1'
reject E014 'LEARN IT WELL f(x: int) int
    TAKE IT BACK 1'
reject E013 'LEARN IT WELL f(x: int) int
    x = 2
    TAKE IT BACK x'
reject E015 'LEARN IT WELL f() void
    TAKE IT BACK
    TAKE IT BACK'
echo 'Function checks passed'
