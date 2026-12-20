#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 10000
        XS = list.append(XS, list.length(XS))
    STAY HERE Q = task.queue(XS, 1)
    LIQUID METAL I = 0
    REPEAT AFFIRMATIVE
        STAY HERE X = task.receive(Q)
        WHAT IF THIS IS A DREAM X == NO CHANCE
            ABORT MISSION
        WHAT IF THIS IS A DREAM X != I
            TALK TO THE HAND I
        LIQUID METAL J = 0
        REPEAT J < 100
            J += 1
        I += 1
    TALK TO THE HAND I
    task.close(Q)
    TALK TO THE HAND task.receive(Q) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:5:19: E004: expected SCREAMING_SNAKE_CASE, try TASK' err; then
        echo 'RED: task.queue rejected before a slow receiver could drain 10000 items'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
grep -q pthread_cond_wait main.c || exit 2
cc -std=c17 -pthread main.c -o run || exit 2
python3 -c 'import subprocess; subprocess.run(["./run"], check=True, timeout=20)' >out || exit 2
printf '10000\nAFFIRMATIVE\n' | cmp - out || exit 2
