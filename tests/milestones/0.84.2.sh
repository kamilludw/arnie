#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE CANCELLED, ISSUE = ioHttpCancelled(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("error")
    WHAT IF THIS IS A DREAM CANCELLED == 1
        TAKE IT BACK bytes.encode("")
    TAKE IT BACK bytes.encode(PATH)

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /ok HTTP/1.1\r\nHost: test\r\n\r\n")
    STAY HERE RESPONSE, ERR = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE _ = ioStdout(RESPONSE)
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -q 'E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_TEST' err; then
    echo 'RED: ioHttpTest cannot record a GET response in memory'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf 'HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 3\r\n\r\n/ok' | cmp - out || exit 2
