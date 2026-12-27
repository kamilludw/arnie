#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >update.arn <<'ARN' || exit 2
WHAT'S IN THIS CARD
    TITLE: string
    POINTS: int

IT'S SHOWTIME
    STAY HERE FIRST = CARD(TITLE = string.concat("A", "da"), POINTS = 2)
    STAY HERE NEXT = CARD(FIRST, POINTS = 3)
    TALK TO THE HAND NEXT.TITLE
    TALK TO THE HAND FIRST.POINTS
    TALK TO THE HAND NEXT.POINTS
ARN
if "$1" run update.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' Ada 2 3 | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Fxq 'update.arn:7:32: E024: record requires named fields' err; then
    echo 'RED: CARD rejects a base record before the POINTS replacement'
    exit 1
else
    cat err >&2
    exit 2
fi
