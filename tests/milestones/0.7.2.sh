#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat > cases.arn <<'ARN' || exit 2
COME OVER AND FIND OUT "bad"
    TALK TO THE HAND "first"
    NO FEAR 2 == 3
    TALK TO THE HAND "unreachable"

COME OVER AND FIND OUT "trap"
    LIQUID METAL n = 0
    NO FEAR 1 / n == 1

COME OVER AND FIND OUT "ok"
    STAY HERE n = 1
    TALK TO THE HAND "last"
    NO FEAR n == 1
ARN
rc=0
"$a" test cases.arn --json >out 2>err || rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' err && ! grep -q 'test FILE' err; then
    echo 'RED: arnie test rejected as an unknown command'
    exit 1
fi
[ "$rc" = 1 ] && [ ! -s err ] || { cat err; exit 2; }
python3 - <<'PY' || exit 2
import json
r = json.load(open("out"))
assert (r["passed"], r["failed"]) == (1, 2)
a, b, c = r["tests"]
assert [x["name"] for x in (a,b,c)] == ["bad","trap","ok"]
assert [x["passed"] for x in (a,b,c)] == [False,False,True]
assert [x["output"] for x in (a,b,c)] == ["first\n","","last\n"]
assert a["expected"] is True and a["actual"] is False
assert (a["line"],a["column"]) == (3,13)
assert open("cases.arn","rb").read()[a["start"]:a["end"]] == b"2 == 3"
assert b["message"] == "division by zero" and b["line"] == 8
PY
tail -4 cases.arn >ok.arn || exit 2
"$a" test ok.arn >out || exit 2
printf 'PASS ok\nlast\n1 passed, 0 failed\n' | cmp - out || exit 2
