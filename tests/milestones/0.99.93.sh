#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE VALUE = string.jsonEncode(["s:a\0\n雪"])
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE
ARN
"$1" emit-c main.arn >main.c || exit 2
grep -q '^static const char \*jsonRead(JsonReader \*r) {' main.c || exit 2
sed '/^static const char \*jsonRead(JsonReader \*r) {/s/$/ fputc(82,stderr);/' main.c >probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>calls || exit 2
printf '%s\n' '"a\u0000\u000a雪"' | cmp - out || exit 2
[ ! -s calls ] && exit 0
printf R | cmp - calls || exit 2
echo "RED: encoding one string called jsonRead once"
exit 1
