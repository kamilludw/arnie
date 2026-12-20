#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
printf '\r\n' >in || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE DATA, FOUND, ERR = ioReadLine(R, 0)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND FOUND
            TALK TO THE HAND bytes.length(DATA)
        STAY HERE _, MORE, LAST = ioReadLine(R, 0)
        WHAT IF THIS IS A DREAM LAST == NO CHANCE
            TALK TO THE HAND MORE
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
if "$1" check main.arn 2>err; then
    "$1" run main.arn >out || exit 2
    printf 'AFFIRMATIVE\n0\nNEGATIVE\nAFFIRMATIVE\n' | cmp - out || exit 2
elif [ "$?" = 1 ] && grep -qx 'main.arn:4:38: E004: expected SCREAMING_SNAKE_CASE, try IO_READ_LINE' err; then
    echo 'RED: ioReadLine is unknown when distinguishing a blank line from EOF'
    exit 1
else
    cat err >&2
    exit 2
fi
