#!/bin/sh
set -u
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >shared.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Box
    Full(string)

LEARN IT WELL unwrap(n: int, box: Box) string
    STAY HERE copy = box
    WHAT IF THIS IS A DREAM n == 0
        HOW DO I LOOK copy
            Full(value)
                TAKE IT BACK value
    TAKE IT BACK unwrap(n - 1, copy)

IT'S SHOWTIME
    STAY HERE shared = string.concat("a", "b")
    TALK TO THE HAND unwrap(10000, Box.Full(shared))
    TALK TO THE HAND shared
ARN
cat >scalar.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL i = 0
    REPEAT i < 10000
        i += 1
    TALK TO THE HAND i
ARN
for name in shared scalar; do
    "$1" fmt "$name.arn" --check || exit 2
    "$1" emit-c "$name.arn" >"$name.c" || exit 2
    cc -std=c17 -DARNIE_ARC_STATS "$name.c" -o "$name" || exit 2
    "./$name" >"$name.out" 2>"$name.err" || exit 2
done
printf 'ab\nab\n' | cmp - shared.out || exit 2
printf '10000\n' | cmp - scalar.out || exit 2
if [ ! -s shared.err ] && [ ! -s scalar.err ]; then
    echo 'RED: no ARC accounting report for shared payloads or scalar loop'
    exit 1
fi
printf 'ARC allocations=0 live=0 live_bytes=0 retains=0 releases=0\n' | cmp - scalar.err || exit 2
awk -F'[ =]' '/^ARC allocations=1 live=0 live_bytes=0 retains=[0-9]+ releases=[0-9]+$/ {
    ok = ($9 >= 10000 && $11 == $9 + 1)
} END {exit !(NR == 1 && ok)}' shared.err || exit 2
cc -std=c17 shared.c -o plain || exit 2
./plain >out 2>err && cmp out shared.out && [ ! -s err ] || exit 2

# Hold one extra reference to a generated allocation, simulating missed cleanup.
printf "IT'S SHOWTIME\r\n    TALK TO THE HAND string.concat(\"a\", \"b\")\r\n" >leak.arn || exit 2
"$1" emit-c leak.arn >leak.c || exit 2
sed -E 's/(String \*(v[0-9]+) = concat.*;)/\1 arc(\2,1);/' leak.c >held.c || exit 2
cc -std=c17 -DARNIE_ARC_STATS held.c -o held || exit 2
./held >out 2>err
[ "$?" = 1 ] || exit 2
grep -Eqx 'ARC leak 2:22 \[36,59\) refs=1 bytes=[1-9][0-9]*' err || exit 2
grep -Eqx 'ARC allocations=1 live=1 live_bytes=[1-9][0-9]* retains=1 releases=1' err || exit 2
