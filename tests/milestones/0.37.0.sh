#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE M = string.regex("🦋東京éé!", "(東(.))(é+)")
    REPEAT OFFSET in M
        TALK TO THE HAND OFFSET
    TALK TO THE HAND list.length(string.regex("abc", "a*bz"))
    TALK TO THE HAND string.regex("abc", "(a)*")[0]
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: string.regex rejected before multilingual capture offsets'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
printf '%s\n' 1 5 1 3 2 3 3 5 0 -1 >expected || exit 2
test ! -s err && cmp expected out || exit 2
