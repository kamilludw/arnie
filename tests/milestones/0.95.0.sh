#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
expected="arnie $(cat VERSION) arm64-apple-macos15.0"
cd "$tmp" || exit 2
install -m 755 "$1" arnie || exit 2
printf "IT'S SHOWTIME\n    TALK TO THE HAND 42\n" >hello.arn || exit 2
./arnie run hello.arn >out && printf '42\n' | cmp - out || exit 2
status=0
./arnie --version >out 2>err || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie ' err && [ ! -s out ]; then
    echo 'RED: installed compiler cannot identify its distribution version and target'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && printf '%s\n' "$expected" | cmp - out || exit 2
status=0
./arnie --version extra >out 2>err || status=$?
[ "$status" = 2 ] && [ ! -s out ] && grep -q '^usage: arnie ' err || exit 2
