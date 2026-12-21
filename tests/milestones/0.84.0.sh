#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >graph.arn <<'ARN' || exit 2
LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

LEARN IT WELL BRANCH(N: int) int
    HE HAD TO SPLIT
        STAY HERE A = STEP(N)
    TAKE IT BACK A

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE B = BRANCH(41)
    LIQUID METAL I = 0
    REPEAT I < 508
        TALK TO THE HAND B
        I += 1
ARN
"$1" build graph.arn -o plain || exit 2
./plain >expected 2>err || exit 2
[ ! -s err ] && [ "$(grep -cx 42 expected)" = 508 ] || exit 2
status=0
"$1" build graph.arn -o measured --trace 2>err || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie .*build FILE' err; then
    echo 'RED: build rejects --trace for a nested task graph followed by 508 prints'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
./measured >actual 2>report || exit 2
cmp expected actual || exit 2
python3 - <<'PY' || exit 2
import json
trace = json.load(open("report"))
events = trace["events"]
assert len(events) == 1024 and trace["dropped"] == 2
times = [e["ns"] for e in events]
assert times[0] == 0 and times == sorted(times)
assert [(e["event"], e["id"], e["parent"]) for e in events[:10]] == [
    ("collect", 0, 0), ("bodies", 0, 0), ("translated", 0, 0), ("run", 0, 0),
    ("call", 1, 0), ("call", 2, 1), ("finish", 2, 1), ("join", 2, 1),
    ("finish", 1, 0), ("join", 1, 0)]
assert [(e["event"], e["id"]) for e in events[10:]] == [
    ("print", 0), ("return", 0)] * 507
PY
