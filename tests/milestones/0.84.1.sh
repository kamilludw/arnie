#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
printf '%s\r\n' '--x' 'Content-Disposition: form-data; name="a"' '' 'abc' '--x--' >form || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL SHOW(NAME: string, _: string, DATA: bytes, _: bool) int
    TALK TO THE HAND NAME
    STAY HERE _ = ioStdout(DATA)
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE R, E = ioReader("form")
    WHAT IF THIS IS A DREAM E == NO CHANCE
        STAY HERE N, ERR = ioMultipart(R, "x", 3, 128, 128, SHOW)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND N
        STAY HERE _ = ioClose(R)
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -q 'E004: expected SCREAMING_SNAKE_CASE, try IO_MULTIPART' err; then
    echo 'RED: ioMultipart is unknown for a single three-byte field'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'a\nabc1\n' | cmp - out || exit 2
