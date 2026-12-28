#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE WORD = string.fromInt(91)
    LIQUID METAL WORDS = [WORD]
    LIQUID METAL I = 0
    REPEAT I < 8
        WORDS = list.append(WORDS, WORD)
        I += 1
    TALK TO THE HAND list.length(WORDS)
    TALK TO THE HAND WORDS[8]
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
grep -q '^static List list_extend(.*) {' main.c || exit 2
sed '/^static List list_extend(.*) {/s/$/ fputc(69,stderr);/' main.c >probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>calls || exit 2
printf '9\n91\n' | cmp - out || exit 2
if printf EEEEEEEEE | cmp -s - calls; then
    echo 'RED: all nine insertions entered list_extend, including five with spare capacity'
    exit 1
fi
# Empty literal storage, then exhaustion at lengths 1, 3 and 7.
printf EEEE | cmp - calls || exit 2
