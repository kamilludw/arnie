#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE A = bytes.baseEncode(bytes.encode("fo"), "base64")
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND A
    STAY HERE B = bytes.baseEncodeChunks([bytes.encode("f"), bytes.encode("o")], "base64")
    WHAT IF THIS IS A DREAM B != NO CHANCE
        TALK TO THE HAND B
    STAY HERE C = bytes.baseDecodeChunks(["Z", "m8", "="], "base64")
    WHAT IF THIS IS A DREAM C != NO CHANCE
        TALK TO THE HAND C == bytes.encode("fo")
    TALK TO THE HAND bytes.baseDecode("Zm8==", "base64") == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: bytes.baseEncode rejected before RFC 4648 chunk and padding checks'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
printf '%s\n' Zm8= Zm8= AFFIRMATIVE AFFIRMATIVE >expected || exit 2
test ! -s err && cmp expected out || exit 2
