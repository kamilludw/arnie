#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >red.arn <<'ARN' || exit 2
COME OVER AND FIND OUT "fixture"
    NO FEAR ioFixture("a", bytes.encode("x"), 0, -1, NEGATIVE) == NO CHANCE
    STAY HERE DATA, ERR = ioRead("a")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        NO FEAR DATA == bytes.encode("x")
    I GUESS NOT
        NO FEAR NEGATIVE
ARN
status=0
"$1" test red.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fxq 'red.arn:2:13: E004: expected SCREAMING_SNAKE_CASE, try IO_FIXTURE' err; then
    echo 'RED: ioFixture missing for test-only reads'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'PASS fixture\n1 passed, 0 failed\n' | cmp - out || exit 2
