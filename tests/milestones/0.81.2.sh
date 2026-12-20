#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
printf null >in || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE TOKENS, FOUND, ERR = ioJsonRead(R, 4)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND FOUND
            TALK TO THE HAND TOKENS[0]
        TALK TO THE HAND ioClose(R) == NO CHANCE
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:4:40: E004: expected SCREAMING_SNAKE_CASE, try IO_JSON_READ' err; then
    echo 'RED: ioJsonRead cannot read a bounded null value'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'AFFIRMATIVE\nnull\nAFFIRMATIVE\n' | cmp - out || exit 2
