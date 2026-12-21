#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
status=0
python3 - "$1" <<'PY' || status=$?
import json
import subprocess
import sys

def frame(method, id=None, **params):
    obj = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        obj["id"] = id
    body = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(body) + body

doc = dict(uri="untitled:test")
pos = dict(line=0, character=0)
wire = b"".join([
    frame("initialize", 1),
    frame("initialized"),
    frame("textDocument/didOpen", textDocument=dict(doc, version=1, text="IT'S SHOWTIME\n    TALK TO THE HAND 42\n")),
    frame("textDocument/didChange", textDocument=dict(doc, version=2),
          contentChanges=[dict(text=None), dict(text="x", range=dict(start=pos, end=pos))]),
    frame("textDocument/didChange", textDocument=dict(doc, version=2),
          contentChanges=[dict(text="# continued\n", range=dict(start=pos, end=pos))]),
    frame("shutdown", 2),
    frame("exit"),
])
p = subprocess.run([sys.argv[1], "lsp"], input=wire, capture_output=True, timeout=30)
if (p.returncode == 1 and b"in offset" in p.stderr
        and b"AttributeError: 'NoneType' object has no attribute 'split'" in p.stderr):
    sys.exit(10)
assert p.returncode == 0 and not p.stderr, p
data = p.stdout
replies = []
while data:
    header, data = data.split(b"\r\n\r\n", 1)
    size = int(header.split(b":")[1])
    replies.append(json.loads(data[:size]))
    data = data[size:]
init, opened, changed, shutdown = replies
assert init["id"] == 1 and shutdown["id"] == 2
assert opened["params"] == dict(doc, version=1, diagnostics=[])
assert changed["params"] == dict(doc, version=2, diagnostics=[])
PY
case $status in
    0) exit 0 ;;
    10) echo 'RED: invalid replacement followed by a ranged edit crashes arnie lsp in offset'; exit 1 ;;
    *) exit 2 ;;
esac
