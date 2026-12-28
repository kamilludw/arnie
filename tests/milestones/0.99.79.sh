#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL DOUBLE(X: int) int
    TAKE IT BACK X + X

IT'S SHOWTIME
    STAY HERE R, ERR = ioReader("main.arn")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND DOUBLE(R)
ARN
"$1" emit-c main.arn >main.c 2>err || exit 2
[ ! -s err ] || exit 2
sed -n '/^static int64_t fn0(.*{/,/^}/p' main.c >pure || exit 2
sed -n '/^int main(/,$p' main.c >entry || exit 2
grep -q '^return v' pure && grep -q 'ioReader(' entry &&
    grep -q 'ioMark = ioSerial' entry && grep -q 'ioCleanup(ioMark)' entry || exit 2
if grep -q 'ioMark = ioSerial' pure && grep -q 'ioCleanup(ioMark)' pure; then
    echo 'RED: pure DOUBLE saves a stream mark and runs cleanup for a reader opened only by entry'
    exit 1
fi
if grep -Eq 'ioMark|ioSerial|ioCleanup' pure; then exit 2; fi
exit 0
