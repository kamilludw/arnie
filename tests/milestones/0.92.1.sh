#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
printf '\170\234\313\110\315\311\311\007\000\006\054\002\025' >in || exit 2
printf hello >expected || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            TALK TO THE HAND ioUnzlib(R, W, 13, 5) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
"$1" run main.arn >log 2>err || {
    if grep -Fq "E004: expected SCREAMING_SNAKE_CASE, try IO_UNZLIB" err; then
        echo "RED: ioUnzlib is unknown for a valid zlib stream"
        exit 1
    fi
    cat err >&2
    exit 2
}
[ ! -s err ] || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' | cmp - log || exit 2
cmp expected out || exit 2
