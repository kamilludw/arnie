#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
printf "a=00=\r\nb" >in || exit 2
printf "a\000b" >expected || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            TALK TO THE HAND ioQuotedDecode(R, W, 8, 3) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
"$1" run main.arn >log 2>err || {
    if grep -Fq "E004: expected SCREAMING_SNAKE_CASE, try IO_QUOTED_DECODE" err; then
        echo "RED: ioQuotedDecode is unknown for a valid quoted-printable body"
        exit 1
    fi
    cat err >&2
    exit 2
}
[ ! -s err ] || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' | cmp - log || exit 2
cmp expected out || exit 2
