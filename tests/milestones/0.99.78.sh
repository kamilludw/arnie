#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE XS = ["a", "b", "c", "d"]
    REPEAT X in XS.sortby((S: string) string => S)
        TALK TO THE HAND X
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] && [ -s main.c ] || exit 2
# Count comparisons without changing the pure selector.
sed "/^static int string_order(.*{/s/$/ fputc('x', stderr);/" main.c >probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
printf 'a\nb\nc\nd\n' | cmp - out || exit 2
if printf xxxx | cmp -s - err; then
    echo 'RED: sorting four ordered strings compares keys four times instead of three'
    exit 1
fi
printf xxx | cmp - err || exit 2
