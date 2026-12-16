#!/bin/sh
set -u
a=$1
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat > input.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU Reply
    Empty
    Pair(int, string)

LEARN IT WELL score(reply: Reply) int
    HOW DO I LOOK reply
        Pair(value: int, _)
            TAKE IT BACK value
        Empty
            TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND score(Reply.Pair(42, "ok"))
    TALK TO THE HAND score(Reply.Empty)
ARN
"$a" check input.arn 2>err || {
    [ "$?" = 1 ] && grep -q 'input.arn:6:5: E003: unknown or unsupported statement' err || { cat err >&2; exit 2; }
    echo 'RED: HOW DO I LOOK with payload and unit arms is unsupported'
    exit 1
}
"$a" run input.arn > actual || exit 2
printf '42\n0\n' | cmp - actual || exit 2
