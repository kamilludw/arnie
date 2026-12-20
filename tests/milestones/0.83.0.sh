#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >sample.arn <<'ARN' || exit 2
LEARN IT WELL HOT(N: int) int
    LIQUID METAL I = 0
    LIQUID METAL SUM = 1
    REPEAT I < N
        SUM = (SUM * 3 + I) % 1000003
        I += 1
    TAKE IT BACK SUM

LEARN IT WELL MAKE(TEXT: string) string
    TAKE IT BACK string.concat(TEXT, "!")

IT'S SHOWTIME
    TALK TO THE HAND HOT(20000000)
    TALK TO THE HAND MAKE("one")
    TALK TO THE HAND MAKE("two")
ARN
"$1" build sample.arn -o plain || exit 2
./plain >expected 2>err || exit 2
[ ! -s err ] && grep -qx 'two!' expected || exit 2
status=0
"$1" build sample.arn -o measured --profile 2>err || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie .*build FILE' err; then
    echo 'RED: build rejects --profile on a checked hot loop and two heap allocations'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
./measured >actual 2>report || exit 2
cmp expected actual || exit 2
python3 - <<'PY' || exit 2
import json
rows = json.load(open("report"))["functions"]
hot, make, entry = rows
assert [(r["file"], r["line"], r["function"]) for r in rows] == [
    ("sample.arn", 1, "HOT"), ("sample.arn", 9, "MAKE"), ("sample.arn", 12, "IT'S SHOWTIME")]
assert hot["cpu_samples"] > 0
assert hot["allocations"] == hot["peak_live_bytes"] == 0
assert make["allocations"] == 2 and make["peak_live_bytes"] == 29
assert entry["allocations"] == entry["peak_live_bytes"] == 0
PY
