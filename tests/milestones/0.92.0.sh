#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >counts.arn <<'ARN' || exit 2
LET'S KICK SOME ICE "allocated"
    TAKE IT BACK string.length(string.concat("12", "34"))

LET'S KICK SOME ICE "boundary"
    TAKE IT BACK 9223372036854775807

LET'S KICK SOME ICE "overflow"
    LIQUID METAL N = 9223372036854775807
    TAKE IT BACK N + 1
ARN
status=0
"$1" bench counts.arn --json >out 2>err || status=$?
[ "$status" = 1 ] && [ ! -s err ] || exit 2
python3 - <<'PY'
import json
try:
    with open("out") as f:
        report = json.load(f)
    a, b, c = report["benchmarks"]
    assert (report["passed"], report["failed"]) == (2, 1)
    assert a["checksum"] == 4 and b["checksum"] == 2**63 - 1
    assert c["message"] == "integer overflow" and "allocations" not in c
    if "allocations" not in a and "allocations" not in b:
        print("RED: benchmark JSON omits allocation counts")
        raise SystemExit(1)
    assert a["allocations"] == a["operations"] == 576
    assert b["allocations"] == 0
except Exception as error:
    print(repr(error))
    raise SystemExit(2)
PY
