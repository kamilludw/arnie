#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >count.arn <<'ARN' || exit 2
LEARN IT WELL SQUARES() [int]
    LIQUID METAL XS: [int] = []
    REPEAT I in [2, 3]
        XS = list.append(XS, I * I)
    TAKE IT BACK XS

LEARN IT WELL SIZE() int
    TAKE IT BACK list.length(SQUARES())

IT'S SHOWTIME
    TALK TO THE HAND SIZE()
    TALK TO THE HAND SIZE()
    TALK TO THE HAND list.length(SQUARES())
ARN
"$1" fmt count.arn --check || exit 2
"$1" emit-c count.arn >count.c 2>err || exit 2
[ ! -s err ] || exit 2
# Count execution of the loop initializer, independently of list capacity.
awk '/^List v[0-9]+ = [{]0[}];$/ {print "puts(\"body\");"; n++}
    {print} END {if (n != 1) exit 2}' count.c >probe.c || exit 2
cc -std=c17 probe.c -o probe || exit 2
./probe >out 2>err || exit 2
[ ! -s err ] || exit 2
if printf 'body\n2\nbody\n2\nbody\n2\n' | cmp -s - out; then
    echo 'RED: three calls evaluated the closed SQUARES body three times'
    exit 1
fi
printf 'body\n2\n2\n2\n' | cmp - out || exit 2
