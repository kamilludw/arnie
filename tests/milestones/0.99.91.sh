#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE A = ioStdoutFragment(bytes.encode("a\0"))
    STAY HERE B = ioStdoutFragment(bytes.encode("b"))
    STAY HERE C = ioStdoutFlush()
    WHAT IF THIS IS A DREAM A != NO CHANCE || B != NO CHANCE || C != NO CHANCE
        ioStatus(1)
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Eq '^main.arn:2:19: E019: unknown (built-in call|function)$' err; then
    echo 'RED: the first buffered stdout fragment is an unknown call'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'a\000b' | cmp - out || exit 2
