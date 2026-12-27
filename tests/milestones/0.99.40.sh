#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL PRODUCT(A: int?, B: int?) int
    WHAT IF THIS IS A DREAM A != NO CHANCE && B != NO CHANCE
        TAKE IT BACK A * B
    TAKE IT BACK -1

IT'S SHOWTIME
    TALK TO THE HAND PRODUCT(6, 7)
    TALK TO THE HAND PRODUCT(NO CHANCE, 7)
    TALK TO THE HAND PRODUCT(6, NO CHANCE)
ARN
if "$1" check main.arn --json >out 2>err; then
    "$1" run main.arn >actual 2>err || exit 2
    [ ! -s err ] || exit 2
    printf '42\n-1\n-1\n' | cmp - actual || exit 2
else
    [ "$?" = 1 ] && [ ! -s out ] || exit 2
    python3 - <<'PY' || exit 2
import json
from pathlib import Path
d = json.loads(Path("err").read_text())
assert (d["code"], d["line"], d["column"]) == ("E010", 3, 22), d
assert Path("main.arn").read_bytes()[d["start"]:d["end"]] == b"A", d
assert d["message"] == "check against NO CHANCE before reading an optional", d
PY
    echo "RED: conjunction lost the proof for A in A * B"
    exit 1
fi
