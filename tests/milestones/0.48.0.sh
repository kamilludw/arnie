#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE SOURCE = " [ \"\\uD83D\\uDE00\", -9223372036854775808, 18446744073709551616, 1.25e+309 ] "
    STAY HERE PARTS = string.jsonParse(SOURCE)
    STAY HERE OUT = string.jsonEncode(PARTS)
    WHAT IF THIS IS A DREAM OUT != NO CHANCE
        TALK TO THE HAND PARTS[1]
        TALK TO THE HAND OUT
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:3:30: E004: expected a built-in call' err; then
        echo 'RED: string.jsonParse rejects a Unicode and numeric round trip'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS main.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
cat >expected <<'OUT' || exit 2
s:😀
["😀",-9223372036854775808,18446744073709551616,1.25e+309]
OUT
cmp expected actual || exit 2
