#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
LEARN IT WELL ANSWER() int
    REPEAT AFFIRMATIVE
        REPEAT
            ABORT MISSION
        TAKE IT BACK 42

IT'S SHOWTIME
    TALK TO THE HAND ANSWER()
ARN
if "$1" check main.arn --json >out 2>err; then
    "$1" run main.arn >actual 2>err || exit 2
    [ ! -s err ] || exit 2
    printf '42\n' | cmp - actual || exit 2
else
    [ "$?" = 1 ] && [ ! -s out ] || exit 2
    python3 - <<'PY' || exit 2
import json
from pathlib import Path
d = json.loads(Path("err").read_text())
assert (d["code"], d["line"], d["column"]) == ("E022", 1, 15), d
assert Path("main.arn").read_bytes()[d["start"]:d["end"]] == b"ANSWER", d
assert d["message"] == "function can reach its end. Add TAKE IT BACK on every path", d
PY
    echo "RED: returning REPEAT AFFIRMATIVE treated as falling through after inner break"
    exit 1
fi
