#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >single.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND (40 + 2)
ARN
cat >multi.arn <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND (
        40 + 2
    )
ARN
"$compiler" run single.arn >expected || exit 2
[ "$(cat expected)" = 42 ] || exit 2
status=0
"$compiler" run multi.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fq 'multi.arn:2:23: E004: expected identifier of at most 63 bytes' err; then
    echo 'RED: native run stops after the opening parenthesis of (40 + 2)'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || { cat err >&2; exit 2; }
cmp expected out || exit 2
