#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL ERROR_AT(B: bytes) int
    STAY HERE MAGIC = bytes.readBE(B, 0, 2)
    WHAT IF THIS IS A DREAM MAGIC == NO CHANCE
        TAKE IT BACK bytes.length(B)
    WHAT IF THIS IS A DREAM MAGIC != 16706
        TAKE IT BACK 0
    STAY HERE COUNT = bytes.readLE(B, 2, 2)
    WHAT IF THIS IS A DREAM COUNT == NO CHANCE
        TAKE IT BACK bytes.length(B)
    WHAT IF THIS IS A DREAM COUNT > 1023
        TAKE IT BACK 2
    WHAT IF THIS IS A DREAM bytes.length(B) > 4
        TAKE IT BACK 4
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE A = bytes.writeBE(bytes.encode("...."), 0, 2, 16706)
    WHAT IF THIS IS A DREAM A != NO CHANCE
        STAY HERE B = bytes.writeLE(A, 2, 2, 513)
        WHAT IF THIS IS A DREAM B != NO CHANCE
            TALK TO THE HAND B == bytes.concat(bytes.encode("AB"), bytes.concat(bytes.fromInt(1), bytes.fromInt(2)))
            TALK TO THE HAND ERROR_AT(B)
            TALK TO THE HAND ERROR_AT(bytes.slice(B, 0, 3))
            TALK TO THE HAND ERROR_AT(A)
            TALK TO THE HAND ERROR_AT(bytes.concat(B, B))
            TALK TO THE HAND bytes.writeLE(B, 2, 2, 65536) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: bytes.readBE rejected before packet round trip and error offsets'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
printf '%s\n' AFFIRMATIVE -1 3 2 4 AFFIRMATIVE >expected || exit 2
test ! -s err && cmp expected out || exit 2
