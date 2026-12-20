#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

LEARN IT WELL BRANCH(N: int) int
    HE HAD TO SPLIT
        STAY HERE A = STEP(N)
    STAY HERE Q = task.queue([A, N], 1)
    LIQUID METAL SUM = 0
    REPEAT AFFIRMATIVE
        STAY HERE ITEM = task.receive(Q)
        WHAT IF THIS IS A DREAM ITEM == NO CHANCE
            ABORT MISSION
        SUM += ITEM
    TAKE IT BACK SUM

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE LEFT = BRANCH(1)
        STAY HERE RIGHT = BRANCH(3)
    TALK TO THE HAND LEFT + RIGHT
ARN
"$1" fmt main.arn --check || exit 2
"$1" emit-c main.arn >main.c || exit 2
cc -std=c17 -pthread main.c -o graph || exit 2
ARNIE_TASK_TRACE=0 ./graph >out 2>err || exit 2
printf '10\n' | cmp - out || exit 2
test ! -s err || exit 2
ARNIE_TASK_TRACE=1 ./graph >out 2>trace || exit 2
printf '10\n' | cmp - out || exit 2
if test ! -s trace; then
    echo 'RED: nested tasks returned 10 but emitted no scheduler trace'
    exit 1
fi
python3 - <<'PY' || exit 2
parents, finished, joined, queues = {}, set(), set(), set()
for line in open("trace"):
    prefix, event, key, *fields = line.split()
    assert prefix == "task" and int(key) > 0
    if event == "start":
        parent, kind, mode = fields
        assert key not in parents and parent not in finished
        if parent == "0":
            assert (kind, mode) == ("call", "thread")
        else:
            assert parents[parent] == "0"
            assert (kind, mode) in (("call", "inline"), ("producer", "thread"))
        parents[key] = parent
    elif event == "finish":
        assert not fields and key in parents and key not in finished
        assert all(k in joined for k, p in parents.items() if p == key)
        finished.add(key)
    elif event == "join":
        parent, ns = fields
        assert key in finished - joined and parent == parents[key] and int(ns) >= 0
        joined.add(key)
    else:
        assert event == "queue" and key in joined - queues
        capacity, sent, received, peak, full, full_ns, empty, empty_ns = map(int, fields)
        assert (capacity, sent, received, peak) == (1, 2, 2, 1)
        assert full >= 1 and full_ns > 0 and empty >= 0 and empty_ns >= 0
        queues.add(key)
roots = {k for k, p in parents.items() if p == "0"}
assert len(roots) == 2 and len(parents) == 6 and parents.keys() == joined
assert len(queues) == 2 and {parents[q] for q in queues} == roots
assert {parents[k] for k in joined - roots - queues} == roots
PY
