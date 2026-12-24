#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL BAD() int
    STAY HERE R, ERR = ioReader("main.arn")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 0
    TAKE IT BACK R

IT'S SHOWTIME
    TALK TO THE HAND BAD() > 0
ARN
"$1" check main.arn >out 2>err || exit 2
test ! -s out && test ! -s err || exit 2
"$1" vet main.arn >out 2>err || exit 2
test ! -s err || exit 2
if test ! -s out; then
    echo 'RED: vet accepts a returned local reader without warning that it closes on return'
    exit 1
fi
diff -u - out <<'EXPECTED' || exit 2
main.arn:5:18: V004: locally opened handle may be closed on return, keep it in the opening function
EXPECTED
