#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE I = bytes.raster(bytes.encode("RGB@"), 1, 1, 4)
    WHAT IF THIS IS A DREAM I != NO CHANCE
        STAY HERE R = bytes.rasterOver(I, I, 0, 0)
        WHAT IF THIS IS A DREAM R != NO CHANCE
            TALK TO THE HAND bytes.at(R, 7)
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:4:29: E004: expected a built-in call' err; then
    echo 'RED: bytes.rasterOver is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf '112\n' | cmp - out || exit 2
