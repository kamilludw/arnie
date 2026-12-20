#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
python3 - "$1" "$tmp" <<'PY' || { status=$?; exit "$status"; }
import json
import subprocess
import sys
from pathlib import Path

compiler, directory = sys.argv[1:]
source = """LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    TALK TO THE HAND "😀 {DOUBL(21)}"
"""
path = Path(directory, "main.arn")
path.write_text(source, encoding="utf8")
check = subprocess.run([compiler, "check", path, "--json"], capture_output=True)
if check.returncode != 1:
    sys.exit(2)
error = json.loads(check.stderr)
if (error["code"], error["start"], error["end"]) != ("E019", 99, 104):
    sys.exit(2)

def pos(column):
    return dict(line=4, character=column)

def span(start, end):
    return dict(start=pos(start), end=pos(end))

wire = bytearray()
def send(method, id=None, **params):
    msg = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        msg["id"] = id
    data = json.dumps(msg, ensure_ascii=False).encode()
    wire.extend(b"Content-Length: %d\r\n\r\n" % len(data) + data)

doc = dict(uri=path.as_uri())
send("initialize", 1)
send("initialized")
send("textDocument/didOpen", textDocument=dict(doc, text=source, version=1, languageId="arnie"))
# A split surrogate must invalidate the whole batch without consuming the version.
send("textDocument/didChange", textDocument=dict(doc, version=2), contentChanges=[
    dict(range=span(31, 31), text="X"), dict(range=span(23, 23), text="!")])
send("textDocument/didChange", textDocument=dict(doc, version=2),
     contentChanges=[dict(range=span(31, 31), text="E")])
send("textDocument/didChange", textDocument=dict(doc, version=1),
     contentChanges=[dict(text="")])
send("textDocument/hover", 2, textDocument=doc, position=pos(28))
send("textDocument/completion", 3, textDocument=doc, position=pos(29))
send("textDocument/hover", 4, textDocument=doc, position=pos(23))
send("textDocument/didClose", textDocument=doc)
send("shutdown", 5)
send("exit")
run = subprocess.run([compiler, "lsp"], input=wire, capture_output=True, timeout=20)
if run.returncode == 2 and run.stderr.startswith(b"usage: arnie check FILE") and not run.stdout:
    print("RED: compiler rejects lsp before replaying E019 and the UTF-16 repair")
    sys.exit(1)
try:
    assert run.returncode == 0 and not run.stderr, run
    data = run.stdout
    replies = []
    while data:
        header, data = data.split(b"\r\n\r\n", 1)
        size = int(header.split(b":")[1])
        replies.append(json.loads(data[:size]))
        data = data[size:]
    init, broken, fixed, hover, items, invalid, closed, shutdown = replies
    assert init["result"]["capabilities"]["textDocumentSync"] == 2
    assert broken["method"] == "textDocument/publishDiagnostics"
    problem, = broken["params"]["diagnostics"]
    assert problem["code"] == "E019" and problem["range"] == span(26, 31)
    assert fixed["params"] == dict(doc, diagnostics=[], version=2)
    assert hover["id"] == 2 and hover["result"]["range"] == span(26, 32)
    assert "DOUBLE(N: int) int" in hover["result"]["contents"]["value"]
    assert [item["label"] for item in items["result"]] == ["DOUBLE"]
    assert invalid["error"]["code"] == -32602
    assert closed["params"] == dict(doc, diagnostics=[])
    assert shutdown["result"] is None and path.read_text(encoding="utf8") == source
except Exception as exc:
    print(repr(exc), run.stdout, file=sys.stderr)
    sys.exit(2)
PY
