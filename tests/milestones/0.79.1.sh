#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
mkdir work || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL USE(PATH: string) int
    STAY HERE KIND, E = ioKind(PATH)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND KIND
        TAKE IT BACK -7
    TAKE IT BACK 1

IT'S SHOWTIME
    STAY HERE N, C, E = ioWithTempFile("work", USE)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND C == NO CHANCE
ARN
"$1" run main.arn >out 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q 'E004: expected SCREAMING_SNAKE_CASE, try IO_WITH_TEMP_FILE$' err; then
        echo 'RED: ioWithTempFile is rejected before its callback runs'
        exit 1
    fi
    exit 2
}
test ! -s err || exit 2
printf 'file\n-7\nAFFIRMATIVE\n' | cmp - out || exit 2
test -z "$(ls -A work)" || exit 2
