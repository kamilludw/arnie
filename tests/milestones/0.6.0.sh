#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > optional.arn <<'ARN' || exit 2
LEARN IT WELL read(x: int?) int
    WHAT IF THIS IS A DREAM x == NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK x

IT'S SHOWTIME
    STAY HERE n: int? = 0
    WHAT IF THIS IS A DREAM n != NO CHANCE
        TALK TO THE HAND n
    TALK TO THE HAND read(NO CHANCE)
    TALK TO THE HAND read(42)
ARN
if ! "$a" check optional.arn 2>err; then
    cat err >&2
    grep -Fq "optional.arn:1:26: E005: expected ')' after parameters" err || exit 2
    echo 'RED: optional parameter rejected at ?'
    exit 1
fi
"$a" run optional.arn > actual || exit 2
printf '0\n-1\n42\n' | cmp - actual || exit 2
