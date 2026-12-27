#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >reply.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU REPLY
    OK(string)
    WAIT
    FAILED(int)

LEARN IT WELL MESSAGE(R: REPLY) string
    HOW DO I LOOK R
        OK(TEXT)
            TAKE IT BACK TEXT
        I GUESS NOT
            TAKE IT BACK "retry"

IT'S SHOWTIME
    TALK TO THE HAND MESSAGE(REPLY.OK("sent"))
    TALK TO THE HAND MESSAGE(REPLY.WAIT)
    TALK TO THE HAND MESSAGE(REPLY.FAILED(7))
ARN
if "$1" run reply.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' sent retry retry | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Fxq 'reply.arn:10:9: E024: unknown variant in match' err; then
    echo 'RED: match treats the final I GUESS NOT as an unknown variant'
    exit 1
else
    cat err >&2
    exit 2
fi
