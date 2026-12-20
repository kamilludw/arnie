#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
python3 - "$1" "$tmp" <<'PY' || exit 2
import json, subprocess, sys
from pathlib import Path

compiler, root = sys.argv[1], Path(sys.argv[2])
source = """WHAT'S IN THIS LEFT
    VALUE: int

WHAT'S IN THIS RIGHT
    VALUE: int

IT'S SHOWTIME
    STAY HERE A = LEFT(VALUE = 4)
    STAY HERE B = RIGHT(VALUE = 5)
    TALK TO THE HAND A.VALUE + B.VALUE
"""
path = root / "main.arn"
path.write_text(source)
subprocess.run([compiler, "check", path], check=True)
def frame(method, id=None, **params):
    obj = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        obj["id"] = id
    data = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(data) + data

doc = dict(uri=path.as_uri())
wire = b"".join([
    frame("initialize", 1), frame("initialized"),
    frame("textDocument/didOpen", textDocument=dict(doc, text=source, version=1)),
    frame("textDocument/rename", 2, textDocument=doc, position=dict(line=9, character=24), newName="COUNT"),
    frame("shutdown", 3), frame("exit")])
run = subprocess.run([compiler, "lsp"], input=wire, check=True, capture_output=True, timeout=20)
assert not run.stderr and path.read_text() == source
data, replies = run.stdout, []
while data:
    head, data = data.split(b"\r\n\r\n", 1)
    n = int(head.split(b":")[1])
    replies.append(json.loads(data[:n]))
    data = data[n:]
_, valid, rename, _ = replies
assert valid["params"]["diagnostics"] == [] and rename["id"] == 2
if rename.get("error", {}).get("code") == -32601:
    (root / "missing").touch()
    sys.exit(0)
lines = source.splitlines(True)
expected = "".join(line.replace("VALUE", "COUNT", 1) if i in (1,7,9) else line for i,line in enumerate(lines))
for edit in rename["result"]["changes"][doc["uri"]]:
    a, b = edit["range"]["start"], edit["range"]["end"]
    i = a["line"]
    lines[i] = lines[i][:a["character"]] + edit["newText"] + lines[i][b["character"]:]
assert "".join(lines) == expected
path.write_text(expected)
subprocess.run([compiler, "build", path, "-o", root / "app"], check=True)
assert subprocess.check_output([root / "app"]) == b"9\n"
PY
if test -f "$tmp/missing"; then
    echo 'RED: textDocument/rename returned Method not found for a resolved field'
    exit 1
fi
