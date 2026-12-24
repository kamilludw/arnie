#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    trap("broken invariant")
ARN
status=0
"$1" run main.arn >out 2>err || status=$?
[ "$status" = 1 ] && [ ! -s out ] || { cat err >&2; exit 2; }
if grep -Fxq 'main.arn:2:5: E004: expected SCREAMING_SNAKE_CASE, try TRAP' err; then
    echo 'RED: trap is rejected as a misnamed identifier'
    exit 1
fi
printf 'main.arn:2:5: trap: broken invariant\n' | cmp - err || exit 2
