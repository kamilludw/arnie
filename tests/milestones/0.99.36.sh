#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
mkdir LIB || exit 2
cat >LIB/divide.arn <<'ARN' || exit 2
## Divide ten.
TURN IT ON LEARN IT WELL DIVIDE(N: int) int
    TAKE IT BACK 10 / N
ARN
cat >main.arn <<'ARN' || exit 2
I HAVE DETAILED FILES LIB

IT'S SHOWTIME
    TALK TO THE HAND LIB.DIVIDE(2)
    TALK TO THE HAND LIB.DIVIDE(0)
ARN
"$1" check main.arn >out 2>err || exit 2
[ ! -s out ] && [ ! -s err ] || exit 2
status=0
"$1" run main.arn >out 2>err || status=$?
[ "$status" = 1 ] && printf '5\n' | cmp - out || exit 2
if printf 'line 8: division by zero\n' | cmp -s - err; then
    echo "RED: division in LIB/divide.arn line 3 reported as line 8"
    exit 1
fi
printf './LIB/divide.arn:3:18: division by zero\n' | cmp - err || exit 2
