#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >equal.arn <<'ARN' || exit 2
WHAT'S IN THIS BOX
    LABEL: string
    ITEMS: [int]

IT'S SHOWTIME
    STAY HERE A = BOX(LABEL = "ab", ITEMS = [1, 2])
    STAY HERE B = BOX(LABEL = "ab", ITEMS = list.append([1], 2))
    TALK TO THE HAND A == B
    TALK TO THE HAND [A] != [BOX(LABEL = "ab", ITEMS = [2, 1])]
    TALK TO THE HAND [1, 2] == [1]
    TALK TO THE HAND {"a", "b"} == {"b", "a"}
ARN
if "$1" run equal.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' AFFIRMATIVE AFFIRMATIVE NEGATIVE AFFIRMATIVE | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Fxq 'equal.arn:8:28: E010: incompatible comparison' err; then
    echo 'RED: equality rejects two BOX values with the same label and list contents'
    exit 1
else
    cat err >&2
    exit 2
fi
