#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE _, _, _, ERR = ioRunTimed(["/bin/sleep", "5"], [], 0, 20)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Timeout
ARN
"$1" run main.arn >out 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:30: E004: expected SCREAMING_SNAKE_CASE, try IO_RUN_TIMED' err; then
        echo 'RED: ioRunTimed cannot cancel a sleeping child at its deadline'
        exit 1
    fi
    exit 2
}
[ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
