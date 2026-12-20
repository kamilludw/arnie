#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >timer.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE H = task.deadline(9223372036854775807)
    STAY HERE DONE = task.wait(H, 0)
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TALK TO THE HAND DONE
ARN
status=0
"$1" run timer.arn >out 2>err || status=$?
if [ "$status" = 1 ] && grep -Fxq 'timer.arn:3:27: E003: expected task.snapshot(handle)' err; then
    echo 'RED: task.wait rejects a zero delay in a live scope'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
