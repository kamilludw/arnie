#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
mkdir maths || exit 2
cat > maths/helper.arn <<'ARN' || exit 2
## Double the input.
TURN IT ON LEARN IT WELL twice(n: int) int
    TAKE IT BACK n * 2
ARN
cat > main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES maths

IT'S SHOWTIME
    TALK TO THE HAND maths.twice(21)
ARN
"$a" run main.arn >out 2>err
rc=$?
if [ "$rc" = 1 ] && grep -q '^main.arn:1:1: E003: expected LEARN IT WELL' err; then
    echo 'RED: the compiler rejects the import before resolving maths.twice'
    exit 1
fi
cat err >&2
[ "$rc" = 0 ] && [ ! -s err ] && printf '42\n' | cmp - out || exit 2
