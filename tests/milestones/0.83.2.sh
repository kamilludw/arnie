#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _, _, ERR = ioHttpsRequest("POST", "https://127.0.0.1/", ["X-Test: yes"], bytes.encode("ping"), "", 0, 64)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Timeout
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'E004: expected SCREAMING_SNAKE_CASE, try IO_HTTPS_REQUEST' err; then
    echo 'RED: ioHttpsRequest rejected before the zero deadline can expire'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] && grep -qx AFFIRMATIVE out || exit 2
