#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >replay.arn <<'ARN' || exit 2
COME OVER AND FIND OUT "deadline"
    STAY HERE H = task.deadline(60000)
    STAY HERE DONE = task.wait(H, 60000)
    NO FEAR DONE != NO CHANCE && !DONE
    STAY HERE NOW = time.monotonic()
    NO FEAR NOW != NO CHANCE && NOW == 60000
    STAY HERE ERR = ioWrite("scratch", bytes.encode("test"))
    NO FEAR ERR == NO CHANCE
    STAY HERE DIR, FOUND, ISSUE = ioLookupEnv("TMPDIR")
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        NO FEAR FOUND
        TALK TO THE HAND DIR
    I GUESS NOT
        NO FEAR NEGATIVE
ARN
"$1" check replay.arn || exit 2
for attempt in 1 2 3; do
    status=0
    "$1" test replay.arn --deterministic >out 2>err || status=$?
    if [ "$status" = 2 ] && grep -Fq 'test FILE [--json|--coverage] |' err; then
        echo 'RED: native test runner rejects --deterministic for a valid timeout case'
        exit 1
    fi
    [ "$status" = 0 ] && [ ! -s err ] && [ ! -e scratch ] || exit 2
    dir=$(sed -n '2p' out) || exit 2
    [ -n "$dir" ] && [ ! -e "$dir" ] || exit 2
    printf 'PASS deadline\n%s\n1 passed, 0 failed\n' "$dir" | cmp - out || exit 2
done
