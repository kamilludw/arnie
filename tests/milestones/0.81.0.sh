#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >sample.arn <<'ARN' || exit 2
LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

LEARN IT WELL SCORE(N: int) int
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK DOUBLE(N)
    I GUESS NOT
        TAKE IT BACK 0

COME OVER AND FIND OUT "positive"
    NO FEAR SCORE(3) == 6

IT'S SHOWTIME
    TALK TO THE HAND SCORE(3)
ARN
"$1" test sample.arn >plain || exit 2
grep -qx 'PASS positive' plain || exit 2
status=0
"$1" test sample.arn --coverage >report 2>err || status=$?
if [ "$status" = 2 ] && grep -q '^usage: arnie .*test FILE' err; then
    echo 'RED: native tests reject --coverage for a partly exercised branch'
    exit 1
fi
[ "$status" = 0 ] && [ ! -s err ] || exit 2
python3 - <<'PY' || exit 2
import json
report = json.load(open("report"))
assert report["passed"] == 1 and report["failed"] == 0
c = report["coverage"]
assert c["statements"] == {"covered": 3, "total": 4}
assert c["branches"] == {"covered": 1, "total": 2}
assert [(p["function"], p["line"], p["kind"], p["hit"]) for p in c["points"]] == [
    ("DOUBLE", 2, "statement", True),
    ("SCORE", 5, "statement", True),
    ("SCORE", 5, "true", True),
    ("SCORE", 5, "false", False),
    ("SCORE", 6, "statement", True),
    ("SCORE", 8, "statement", False)]
PY
