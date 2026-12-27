#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
printf "IT'S SHOWTIME\n    TALK TO THE HAND 0\n" >main.arn || exit 2
printf 'COME OVER AND FIND OUT "root"\n    NO FEAR 6 * 7 == 42\n' >root_test.arn || exit 2
printf 'module DEMO\n' >arnie.mod || exit 2
if "$1" test . >out 2>err; then
    [ ! -s err ] || exit 2
    printf 'PASS root\n1 passed, 0 failed\n' | cmp - out || exit 2
else
    [ "$?" = 1 ] && [ ! -s out ] || exit 2
    grep -Fx './main.arn:1:1: E007: project root requires only main.arn' err >/dev/null || exit 2
    echo 'RED: arnie test . rejects root_test.arn next to a manifest entry'
    exit 1
fi
