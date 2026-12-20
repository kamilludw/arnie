#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat >"$tmp/main.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND string.hasPrefix("arnie", "ar")
ARN
if "$1" check "$tmp/main.arn" 2>"$tmp/error"; then
    "$1" run "$tmp/main.arn" >"$tmp/out" || exit 2
    echo AFFIRMATIVE | cmp - "$tmp/out" || exit 2
elif [ "$?" -eq 1 ] && grep -Fq ':2:29: E004: expected a built-in call' "$tmp/error"; then
    echo "RED: string.hasPrefix is rejected as an unknown built-in"
    exit 1
else
    cat "$tmp/error" >&2
    exit 2
fi
