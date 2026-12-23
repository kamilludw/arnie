#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >answer.arn <<'ARN' || exit 2
JUDGMENT DAY IS INEVITABLE ANSWER = 42
IT'S SHOWTIME
    TALK TO THE HAND ANSWER
ARN
status=0
"$compiler" run answer.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq "answer.arn:1:1: E003: expected LEARN IT WELL or IT'S SHOWTIME" err; then
    echo 'RED: a top-level integer constant is parsed as a function'
    exit 1
fi
printf '42\n' >expected || exit 2
[ "$status" = 0 ] && [ ! -s err ] && cmp expected out || { cat err >&2; exit 2; }
