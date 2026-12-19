#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE ERR = ioReplace("東京", bytes.encode("new"))
    TALK TO THE HAND ERR == NO CHANCE
    STAY HERE BAD = ioReplace("missing/東京", bytes.encode("new"))
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TALK TO THE HAND BAD == IoError.Open
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:21: E004: expected SCREAMING_SNAKE_CASE, try IO_REPLACE' err; then
        echo 'RED: compiler rejects ioReplace on a Unicode path'
        exit 1
    fi
    exit 2
}
printf old >東京 || exit 2
# Interrupt immediately before the commit point.
sed '/^#include <stdio.h>/a\
#define rename(a,b) (exit(77), -1)
' main.c >stop.c || exit 2
cc -std=c17 stop.c -o stop || exit 2
status=0
./stop || status=$?
test "$status" = 77 && printf old | cmp - 東京 || exit 2
cc -std=c17 main.c -o main || exit 2
./main >out || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' | cmp - out || exit 2
printf new | cmp - 東京 || exit 2
test ! -e missing || exit 2
