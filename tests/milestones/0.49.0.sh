#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT'S IN THIS INNER
    N: int?

WHAT'S IN THIS DOC
    ITEM: INNER?

IT'S SHOWTIME
    STAY HERE D = string.jsonDecode("\{\"ITEM\":\{\"N\":null\}\}", DOC)
    WHAT IF THIS IS A DREAM D != NO CHANCE
        STAY HERE I = D.ITEM
        WHAT IF THIS IS A DREAM I != NO CHANCE
            TALK TO THE HAND I.N == NO CHANCE
    STAY HERE M = string.jsonIssue("\{\"ITEM\":\{\}\}", DOC)
    STAY HERE W = string.jsonIssue("\{\"ITEM\":\{\"N\":false\}\}", DOC)
    WHAT IF THIS IS A DREAM M != NO CHANCE
        TALK TO THE HAND M
    WHAT IF THIS IS A DREAM W != NO CHANCE
        TALK TO THE HAND W
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:8:26: E004: expected a built-in call' err; then
        echo 'RED: string.jsonDecode rejects nested optional fields'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS main.c -o program || exit 2
./program >actual 2>err || exit 2
grep -q 'live=0 live_bytes=0' err || exit 2
cat >expected <<'OUT' || exit 2
AFFIRMATIVE
$.ITEM.N: missing
$.ITEM.N: expected int
OUT
cmp expected actual || exit 2
