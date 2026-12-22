#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE F = string.parseAddressList("\"Doe, Jo\" <jo@example.org>,a@b.net")
    TALK TO THE HAND string.join(F, "|")
    STAY HERE S = string.formatAddressList(F)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TALK TO THE HAND S
ARN
status=0
"$1" run red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'red.arn:2:26: E004: expected a built-in call' err; then
    echo 'RED: string.parseAddressList is missing'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
cmp - out <<'EXPECTED' || exit 2
Doe, Jo|jo@example.org||a@b.net
"Doe, Jo" <jo@example.org>, a@b.net
EXPECTED
