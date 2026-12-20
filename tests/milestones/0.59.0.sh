#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL COUNT(XS: [string], LIMIT: int) int
    LIQUID METAL I = 0
    REPEAT I < 1000
        STAY HERE COPY = XS
        WHAT IF THIS IS A DREAM I >= LIMIT
            TAKE IT BACK I
        I += string.length(COPY[0])
    TAKE IT BACK I

IT'S SHOWTIME
    STAY HERE N = 7
    STAY HERE XS = ["{N}"]
    STAY HERE STOP = task.deadline(1)
    YOU'RE FIRED STOP
    HE HAD TO SPLIT
        STAY HERE A = COUNT(XS, 1000)
        STAY HERE B = COUNT(XS, task.snapshot(STOP))
        STAY HERE C = COUNT(XS, 1000)
        STAY HERE D = COUNT(["{N}"], 1)
    TALK TO THE HAND A + B + C + D
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:16:29: E010: task parameters and results require unmanaged values' err; then
        echo 'RED: shared string list rejected before cancellation and join'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cc -std=c17 -pthread -fsanitize=thread main.c -o race || exit 2
./race >out || exit 2
printf '2001\n' | cmp - out || exit 2
# Counter builds execute tasks inline. Verify the same ownership paths separately.
cc -std=c17 -pthread -DARNIE_ARC_STATS -fsanitize=address,undefined main.c -o counts || exit 2
./counts >out 2>stats || { cat stats >&2; exit 2; }
printf '2001\n' | cmp - out || exit 2
grep -q '^ARC allocations=2 live=0 live_bytes=0 ' stats || exit 2
