#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >look.arn <<'ARN' || exit 2
LEARN IT WELL KNOWN(KEY: string) bool
    TAKE IT BACK set.contains({"x"}, KEY)

LEARN IT WELL VALUE(KEY: string) int
    STAY HERE M = {"x": 7}
    STAY HERE N = M[KEY]
    WHAT IF THIS IS A DREAM N != NO CHANCE
        TAKE IT BACK N
    TAKE IT BACK 0

IT'S SHOWTIME
    REPEAT KEY in ["x", "y"]
        TALK TO THE HAND KNOWN(KEY)
        TALK TO THE HAND VALUE(KEY)
ARN
"$1" fmt look.arn --check || exit 2
"$1" emit-c look.arn >look.c 2>err || exit 2
[ ! -s err ] || exit 2
cc -std=c17 -DARNIE_MAP_STATS look.c -o look || exit 2
./look >out 2>stats || exit 2
printf 'AFFIRMATIVE\n7\nNEGATIVE\n0\n' | cmp - out || exit 2
if printf 'growths=4 probes=8 max_probe=1\n' | cmp -s - stats; then
    echo 'RED: two calls per literal constructed four singleton tables'
    exit 1
fi
printf 'growths=2 probes=6 max_probe=1\n' | cmp - stats || exit 2
