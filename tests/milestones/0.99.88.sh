#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE B = bytes.encode("aba")
    STAY HERE Q = bytes.encode("a")
    STAY HERE FROM = 1
    STAY HERE POS = bytes.searchFrom(B, Q, FROM)
    WHAT IF THIS IS A DREAM POS != NO CHANCE
        TALK TO THE HAND POS
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fqx 'main.arn:5:21: E019: unknown built-in call' err; then
    echo 'RED: bytes.searchFrom is unknown when resuming after the first a'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '2\n' | cmp - out || exit 2
