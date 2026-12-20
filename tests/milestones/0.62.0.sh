#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE BASE = "http://a/b/c/d;p?q"
    STAY HERE VALUE = string.queryEncode("a b+&/é")
    STAY HERE BACK = string.queryDecode(VALUE)
    WHAT IF THIS IS A DREAM BACK != NO CHANCE
        TALK TO THE HAND BACK
    STAY HERE TARGET = string.urlResolve(BASE, "../g%2Fh?k={VALUE}&k=2#s")
    WHAT IF THIS IS A DREAM TARGET != NO CHANCE
        STAY HERE PARTS = string.urlParse(TARGET)
        TALK TO THE HAND string.join(PARTS, "|")
        TALK TO THE HAND string.join(PARTS, "") == TARGET
    TALK TO THE HAND string.queryDecode("%ff") == NO CHANCE
    TALK TO THE HAND list.length(string.urlParse("bad%2"))
    TALK TO THE HAND list.length(string.urlParse(""))
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:3:30: E004: expected a built-in call' err; then
        echo 'RED: string.queryEncode rejected before URL round trip'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 main.c -o main || exit 2
./main >actual || exit 2
cat >expected <<'OUT' || exit 2
a b+&/é
http:|//a|/b/g%2Fh|?k=a%20b%2B%26%2F%C3%A9&k=2|#s
AFFIRMATIVE
AFFIRMATIVE
0
5
OUT
diff -u expected actual || exit 2
