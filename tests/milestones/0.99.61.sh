#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >probe.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE N, B, CUT, ERR = ioRunInherit(["/usr/bin/printenv", "ARNIE_SAMPLE"], [], 32)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND CUT
        TALK TO THE HAND ioStdout(B) == NO CHANCE
ARN
if env -i PATH=/usr/bin:/bin ARNIE_SAMPLE=spring "$1" run probe.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' 0 NEGATIVE spring AFFIRMATIVE | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Fxq 'probe.arn:2:32: E019: unknown built-in call' err; then
    echo 'RED: ioRunInherit cannot pass the synthetic parent setting to printenv'
    exit 1
else
    cat err >&2
    exit 2
fi
