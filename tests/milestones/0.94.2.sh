#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE IM = bytes.raster(bytes.encode("RGB\0"), 1, 1, 4)
    WHAT IF THIS IS A DREAM IM != NO CHANCE
        STAY HERE R = bytes.rasterRow(IM, 0)
        WHAT IF THIS IS A DREAM R != NO CHANCE
            TALK TO THE HAND bytes.at(R, 3)
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: bytes.raster is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '0\n' | cmp - out || exit 2
