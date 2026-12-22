#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE F = string.parseMediaType("Text/PLAIN; Z=\"a;b\\\"c\"; A=One")
    TALK TO THE HAND string.join(F, "|")
    STAY HERE S = string.formatMediaType(F)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TALK TO THE HAND S
    TALK TO THE HAND list.length(string.parseMediaType("text/plain; a=x; A=x"))
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: string.parseMediaType is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
cmp - out <<'EXPECTED' || exit 2
text/plain|a|One|z|a;b"c
text/plain; a=One; z="a;b\"c"
0
EXPECTED
