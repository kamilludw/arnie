#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
# a and i start in the same bucket in the initial eight-slot table.
cat >input.arn <<'ARN'
WHAT'S IN THIS Token
    text: string

DO IT LEARN IT WELL mark(s: string) string
    TALK TO THE HAND s
    TAKE IT BACK string.concat("", s)

LEARN IT WELL findToken(m: {string: Token}) Token?
    TAKE IT BACK m["a"]

IT'S SHOWTIME
    STAY HERE nul = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM nul != NO CHANCE
        STAY HERE key = string.concat(nul, "x")
        STAY HERE result = {"": "empty", nul: "short", key: string.concat("o", "k")}[string.concat(nul, "x")]
        WHAT IF THIS IS A DREAM result != NO CHANCE
            TALK TO THE HAND result
    LIQUID METAL m={"a":Token(text=mark("one")),"i":Token(text=mark("two")),"a":Token(text=mark("three"))}
    STAY HERE old = m
    m = map.put(m, mark("i"), Token(text = mark("four")))
    TALK TO THE HAND map.length(m)
    REPEAT key, item in m
        TALK TO THE HAND "{key} {item.text}"
        m = {}
    STAY HERE first = findToken(old)
    WHAT IF THIS IS A DREAM first != NO CHANCE
        TALK TO THE HAND first.text
    REPEAT item in old
        TALK TO THE HAND item.text
    TALK TO THE HAND m["i"] == NO CHANCE
    LIQUID METAL table: {string: string} = {}
    REPEAT map.length(table) < 1000
        STAY HERE k = "{map.length(table)}"
        table = map.put(table, k, string.concat(k, "!"))
    STAY HERE alias = table
    table = map.put(table, "", "new")
    TALK TO THE HAND alias[""] == NO CHANCE
    REPEAT k, value in alias
        STAY HERE found = table[k]
        WHAT IF THIS IS A DREAM found == NO CHANCE
            TALK TO THE HAND "missing"
        I GUESS NOT
            WHAT IF THIS IS A DREAM found != value
                TALK TO THE HAND "wrong"
    TALK TO THE HAND "{map.length({"x": 0})}"
ARN
"$a" fmt input.arn --stdout >formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn >program.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all program.c -o program
./program >out 2>err
grep -q ' live=0 live_bytes=0 ' err
printf '%s\n' ok one two three i four 2 'a three' 'i four' three three two AFFIRMATIVE AFFIRMATIVE 1 | cmp - out
reject() {
    printf "IT'S SHOWTIME\n    %s\n" "$2" >bad.arn
    if "$a" check bad.arn 2>err; then exit 1; fi
    grep -Fq "$1" err || { cat err; exit 1; }
}
reject E017 'STAY HERE m: {bool: int} = {}'
reject E010 'STAY HERE m = {}'
reject E010 'STAY HERE m = {AFFIRMATIVE: 2}'
reject E010 'STAY HERE m = {"a": 1, "b": ""}'
reject E010 'STAY HERE m = {"a": [1]}'
reject E010 'TALK TO THE HAND {"a": 0}[1]'
reject E010 'TALK TO THE HAND {"a": 0}["a"]'
reject E010 'STAY HERE m = map.put({"a": 1}, "b", NEGATIVE)'
reject E010 'STAY HERE m = list.length({"a": 1})'
reject E005 'STAY HERE m = {"a" 1}'
reject E010 'STAY HERE m = map.delete(1, "a")'
reject E010 'STAY HERE m = map.delete({"a": 1}, 2)'
reject E021 'STAY HERE m = map.delete({"a": 1})'
reject E021 'STAY HERE m = map.delete({"a": 1}, "a", 2)'
cat >delete.arn <<'ARN'
WHAT'S IN THIS Token
    text: string

DO IT LEARN IT WELL mark(s: string) string
    TALK TO THE HAND s
    TAKE IT BACK string.concat("", s)

IT'S SHOWTIME
    LIQUID METAL m: {string: Token} = map.delete({}, "")
    TALK TO THE HAND map.length(m)
    m = map.delete({"a": Token(text = mark("first")), "i": Token(text = mark("middle")), "q": Token(text = mark("last"))}, mark("a"))
    STAY HERE alias = m
    m = map.delete(m, "q")
    REPEAT k, v in m
        m = map.delete(m, k)
        TALK TO THE HAND v.text
    TALK TO THE HAND map.length(m)
    REPEAT key, item in alias
        TALK TO THE HAND "{key} {item.text}"
ARN
"$a" fmt delete.arn --stdout >formatted.arn
"$a" fmt formatted.arn --check
"$a" emit-c formatted.arn >program.c
cc -std=c17 -DARNIE_ARC_STATS -fsanitize=address,undefined -fno-sanitize-recover=all program.c -o program
./program >out 2>err
grep -q ' live=0 live_bytes=0 ' err
printf '%s\n' 0 first middle last a middle 0 'i middle' 'q last' | cmp - out
