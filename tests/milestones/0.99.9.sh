#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
COME OVER AND FIND OUT "guard"
    STAY HERE PATH, ERR = ioRel("a", "a")
    NO FEAR ERR == NO CHANCE && PATH == "."

IT'S SHOWTIME
    TALK TO THE HAND 1
ARN
status=0
"$1" test main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq 'main.arn:2:21: E020: unchecked error. Test against NO CHANCE or return it' err; then
    echo 'RED: NO FEAR leaves the error unchecked after a guarded result read'
    exit 1
fi
printf 'PASS guard\n1 passed, 0 failed\n' >expected || exit 2
[ "$status" = 0 ] && [ ! -s err ] && cmp expected out || { cat err >&2; exit 2; }
