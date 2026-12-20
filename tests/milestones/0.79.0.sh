#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _ = ioClose(1)
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        WHAT IF THIS IS A DREAM AFFIRMATIVE
            WHAT IF THIS IS A DREAM AFFIRMATIVE
                WHAT IF THIS IS A DREAM AFFIRMATIVE
                    TALK TO THE HAND string.concat("hello", "")
ARN
"$1" check main.arn >out 2>err || exit 2
test ! -s out && test ! -s err || exit 2
"$1" vet main.arn >out 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 2 ] && grep -q '^usage: arnie check ' err && ! grep -q 'vet FILE' err; then
        echo 'RED: vet rejects a checked program with usage instead of three advisories'
        exit 1
    fi
    exit 2
}
test ! -s err || exit 2
diff -u - out <<'EXPECTED' || exit 2
main.arn:2:19: V001: discarded ioClose result, check for close errors
main.arn:6:17: V002: deeply nested conditional, consider a guard or helper
main.arn:7:38: V003: concatenating an empty string, use the other operand
EXPECTED
cat >clean.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE CLOSED = ioClose(1)
    WHAT IF THIS IS A DREAM CLOSED == NO CHANCE
        WHAT IF THIS IS A DREAM AFFIRMATIVE
            WHAT IF THIS IS A DREAM AFFIRMATIVE
                TALK TO THE HAND string.concat("hello", "!")
ARN
"$1" vet clean.arn >out 2>err || exit 2
test ! -s out && test ! -s err || exit 2
echo '    TALK TO THE HAND 1 + "bad"' >>main.arn || exit 2
status=0
"$1" check main.arn >out 2>expected || status=$?
test "$status" = 1 && grep -q E010 expected || exit 2
status=0
"$1" vet main.arn >out 2>err || status=$?
test "$status" = 1 && test ! -s out && cmp expected err || exit 2
