#!/bin/sh
set -eu
a=$PWD/build/arnie
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
cat >input.arn <<'ARN'
DO IT LEARN IT WELL ping() string
    TALK TO THE HAND "unexpected"
    TAKE IT BACK "x"

IT'S SHOWTIME
    STAY HERE s = "é"
    TALK TO THE HAND "  \{#\} { string.concat(s,"#{ 2+3 }") }  " # comment
    TALK TO THE HAND "{NEGATIVE && "{ping()}" == "x"}"
ARN
sed 's/{ string.concat(s,"#{ 2+3 }") }  " #/{string.concat(s, "#{2 + 3}")}  "  #/' input.arn >expected
"$a" fmt input.arn --stdout >formatted
diff -u expected formatted
mv formatted program.arn
"$a" fmt program.arn --check
"$a" emit-c program.arn >program.c
cc -std=c17 -fsanitize=address,undefined -fno-sanitize-recover=all -DARNIE_ARC_STATS program.c -o program
./program >out 2>err
printf '  {#} é#5  \nNEGATIVE\n' | cmp - out
grep -q '^ARC allocations=4 live=0 live_bytes=0 ' err
cat >pure.arn <<'ARN'
DO IT LEARN IT WELL ping() int
    TALK TO THE HAND "x"
    TAKE IT BACK 1

LEARN IT WELL label() string
    TAKE IT BACK "{ping()}"

IT'S SHOWTIME
    TALK TO THE HAND label()
ARN
if "$a" check pure.arn 2>err; then exit 1; fi
grep -q E018 err
