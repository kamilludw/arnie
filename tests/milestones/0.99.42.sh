#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
TRUST ME SINK
    DO IT LEARN IT WELL WRITE(MESSAGE: string) void

WHAT'S IN THIS SILENT
    ID: int

WHAT'S IN THIS CONSOLE
    PREFIX: string

YOU ARE JOHN CONNOR SINK for SILENT
    LEARN IT WELL WRITE(_: string) void
        TAKE IT BACK

YOU ARE JOHN CONNOR SINK for CONSOLE
    DO IT LEARN IT WELL WRITE(TEXT: string) void
        TALK TO THE HAND string.concat(self.PREFIX, TEXT)
        TAKE IT BACK

DO IT LEARN IT WELL SEND(OUT: SINK, TEXT: string) void
    OUT.WRITE(TEXT)
    TAKE IT BACK

IT'S SHOWTIME
    SEND(SILENT(ID = 0), "hidden")
    SEND(CONSOLE(PREFIX = "> "), "visible")
ARN
if "$1" check main.arn --json >out 2>err; then
    [ ! -s err ] || exit 2
    "$1" run main.arn >actual 2>err || exit 2
    [ ! -s err ] || exit 2
    printf '> visible\n' | cmp - actual || exit 2
else
    [ "$?" = 1 ] && [ ! -s out ] || exit 2
    python3 - <<'PY' || exit 2
import json
from pathlib import Path
d = json.loads(Path("err").read_text())
assert (d["code"], d["message"]) == ("E017", "method signature mismatch"), d
req, = d["related"]
for location, line in ((d, 11), (req, 2)):
    assert location["line"] == line, d
    assert Path("main.arn").read_bytes()[location["start"]:location["end"]] == b"WRITE", d
PY
    echo "RED: a pure WRITE cannot implement the DO IT requirement of SINK"
    exit 1
fi
