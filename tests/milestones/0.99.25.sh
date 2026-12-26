#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE N, B, CUT, ERR = ioRunInput(["/bin/cat"], [], bytes.fromInt(0), 1)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND CUT
        TALK TO THE HAND ioStdout(B) == NO CHANCE
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:32: E004: expected SCREAMING_SNAKE_CASE, try IO_RUN_INPUT' err; then
    echo 'RED: cannot send a zero byte to cat and capture it after EOF'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
printf '0\nNEGATIVE\n\000AFFIRMATIVE\n' | cmp - out || exit 2
