#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE S = "é👩🏽‍💻東京क्ष🇵🇱"
    STAY HERE PARTS = string.graphemes(S)
    TALK TO THE HAND bytes.length(bytes.encode(S))
    TALK TO THE HAND string.length(S)
    TALK TO THE HAND list.length(PARTS)
    REPEAT PART in PARTS
        TALK TO THE HAND PART
    TALK TO THE HAND list.length(string.graphemes(""))
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:3:.*E004: expected a built-in call' err; then
        echo 'RED: string.graphemes rejected before checking six multilingual clusters'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
[ ! -s err ] || exit 2
printf '%s\n' 41 13 6 'é' '👩🏽‍💻' 東 京 'क्ष' '🇵🇱' 0 >expected || exit 2
cmp expected out || exit 2
"$1" fmt main.arn --check || exit 2
