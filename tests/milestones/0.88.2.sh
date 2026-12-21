#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    REPEAT OFFSET in string.regexAll("🦋a猫aa", "(a+)", 2)
        TALK TO THE HAND OFFSET
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:29: E004: expected a built-in call' err; then
        echo 'RED: string.regexAll rejected before successive capture offsets'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 main.c -o main || exit 2
./main >out 2>err || exit 2
printf '%s\n' 1 2 1 2 3 5 3 5 >expected || exit 2
test ! -s err && cmp expected out || exit 2
