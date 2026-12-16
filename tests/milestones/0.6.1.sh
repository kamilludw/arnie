#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > join.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL n: int? = 42
    WHAT IF THIS IS A DREAM n != NO CHANCE
        WHAT IF THIS IS A DREAM AFFIRMATIVE
            n = NO CHANCE
        TALK TO THE HAND n
ARN
"$a" check join.arn 2>err
[ "$?" = 1 ] || exit 2
grep -Fq 'join.arn:6:26: E010: check against NO CHANCE' err || exit 2
if grep -Fxq 'join.arn:2:18: declared here' err; then
    cat err >&2
    echo 'RED: missing reassignment at join.arn:5:13'
    exit 1
fi
grep -Fxq 'join.arn:5:13: reassignment invalidated optional proof here' err || exit 2
