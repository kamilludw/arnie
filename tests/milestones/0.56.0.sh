#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
WHAT THE HELL ARE YOU PROBLEM
    CANCELLED

LEARN IT WELL WORK(LIMIT: int) (int, PROBLEM?)
    LIQUID METAL NOW = 4
    REPEAT NOW < 7
        STAY HERE DATA = "tick {NOW}"
        WHAT IF THIS IS A DREAM NOW >= LIMIT
            TAKE IT BACK 0, PROBLEM.CANCELLED
        NOW += string.length(DATA) - 5
    TAKE IT BACK NOW, NO CHANCE

DO IT LEARN IT WELL RUN(H: int) int
    STAY HERE ROOT = task.deadline(5)
    STAY HERE FIRST = task.child(ROOT, 9)
    STAY HERE OTHER = task.deadline(8)
    STAY HERE STOP = task.child(OTHER, 9)
    YOU'RE FIRED STOP
    HE HAD TO SPLIT
        STAY HERE A, E = WORK(task.snapshot(FIRST))
        STAY HERE B, F = WORK(task.snapshot(OTHER))
        STAY HERE C, G = WORK(task.snapshot(STOP))
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND A
    I GUESS NOT
        TALK TO THE HAND E == PROBLEM.CANCELLED
    WHAT IF THIS IS A DREAM F == NO CHANCE
        TALK TO THE HAND B
    WHAT IF THIS IS A DREAM G == NO CHANCE
        TALK TO THE HAND C
    I GUESS NOT
        TALK TO THE HAND G == PROBLEM.CANCELLED
    TAKE IT BACK H

IT'S SHOWTIME
    STAY HERE ID, CLOSED, OPENED = ioWithStream("main.arn", NEGATIVE, RUN)
    WHAT IF THIS IS A DREAM OPENED == NO CHANCE
        TALK TO THE HAND CLOSED == NO CHANCE
        STAY HERE AGAIN = ioClose(ID)
        TALK TO THE HAND AGAIN != NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:14:22: E004: expected SCREAMING_SNAKE_CASE, try TASK' err; then
        echo 'RED: task.deadline rejected before child cancellation and cleanup'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
printf 'AFFIRMATIVE\n7\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n' >want || exit 2
cc -std=c17 main.c -o run || exit 2
./run >out || exit 2
cmp want out || exit 2
cc -std=c17 -DARNIE_ARC_STATS main.c -o stats || exit 2
./stats >out 2>err || exit 2
cmp want out || exit 2
grep -Eq 'allocations=[1-9][0-9]* live=0 live_bytes=0 ' err || exit 2
