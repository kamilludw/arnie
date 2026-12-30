#!/bin/sh
set -u
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT

# Always translate the sources beside the supplied mixed build, including in replay.
cd "$(dirname "$1")/.." || exit 2
"$1" independent-host >"$d/host.c" || exit 2
"$1" scanner-ir src/scanner.arn >"$d/scanner.c" || exit 2
"$1" driver-project-ir src/driver.arn >"$d/driver.c" || exit 2
cc -std=c17 -Dmain=arnie_tokens -c "$d/scanner.c" -o "$d/scanner.o" || exit 2
cc -std=c17 -include src/native.h -Dmain=arnie_driver -c "$d/driver.c" -o "$d/driver.o" || exit 2
cc -std=c17 "$d/host.c" "$d/scanner.o" "$d/driver.o" -o "$d/compiler" || exit 2
cd "$d" || exit 2
printf "%s\n" "IT'S SHOWTIME" "    TALK TO THE HAND 42" >sample.arn || exit 2
./compiler check sample.arn || exit 2
status=0
./compiler check sample.arn --json >out 2>err || status=$?
if [ "$status" = 2 ] && [ ! -s out ] && grep -q '^usage: arnie check FILE |' err; then
    echo 'RED: independent check rejects --json on a valid program'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '%s\n' '{"version":2,"errors":[]}' | cmp - out || exit 2
