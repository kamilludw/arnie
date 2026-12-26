#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE TAGS, ERR = ioHttpHeaderValues(ID, "X-Tag")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        REPEAT TAG in TAGS
            TALK TO THE HAND TAG
    TAKE IT BACK bytes.encode(PATH)

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET / HTTP/1.1\r\nHost: test\r\nX-Tag: one\r\nx-tag: two\r\n\r\n")
    STAY HERE _, ERR = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND AFFIRMATIVE
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:27: E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_HEADER_VALUES' err; then
    echo 'RED: cannot read both X-Tag request values in wire order'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'one\ntwo\nAFFIRMATIVE\n' | cmp - out || exit 2
