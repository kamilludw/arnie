#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
python3 - "$1" "$d" <<'PY' || exit 2
import json
from pathlib import Path
import subprocess
import sys

compiler, root = sys.argv[1], Path(sys.argv[2])
path = root / "main.arn"
doc = dict(uri=path.as_uri())
prefix = "IT'S SHOWTIME\r\n    TALK TO THE HAND \"😀\""
source = prefix + ";\r\n"
path.write_bytes(source.encode())

def frame(method, id=None, **params):
    obj = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        obj["id"] = id
    data = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(data) + data

def session(*requests):
    wire = b"".join([frame("initialize", 1), frame("initialized"),
                     frame("textDocument/didOpen", textDocument=dict(doc, text=source, version=1)),
                     *requests, frame("shutdown", 99), frame("exit")])
    run = subprocess.run([compiler, "lsp"], input=wire, check=True, capture_output=True, timeout=20)
    assert not run.stderr and path.read_bytes() == source.encode()
    data, replies = run.stdout, []
    while data:
        head, data = data.split(b"\r\n\r\n", 1)
        n = int(head.split(b":")[1])
        replies.append(json.loads(data[:n]))
        data = data[n:]
    return replies[:-1]

def change(version, text):
    return frame("textDocument/didChange", textDocument=dict(doc, version=version),
                 contentChanges=[dict(text=text)])

def action(diag, bounds=None):
    return frame("textDocument/codeAction", 2, textDocument=doc, range=bounds or diag["range"],
                 context=dict(diagnostics=[diag], only=["quickfix"]))

def diagnostic(reply):
    [item] = reply["params"]["diagnostics"]
    return item

_, opened = session()
diag = diagnostic(opened)
start = dict(line=1, character=25)
assert diag["code"] == "E003" and diag["range"] == dict(start=start, end=start)
init, _, response = session(action(diag))
if response.get("error", {}).get("code") == -32601:
    (root / "missing").touch()
    sys.exit(0)
assert init["result"]["capabilities"]["codeActionProvider"]
[fix] = response["result"]
assert fix["kind"] == "quickfix"
[patch] = fix["edit"]["documentChanges"]
assert patch["textDocument"] == dict(doc, version=1)
[edit] = patch["edits"]
assert edit == dict(range=dict(start=start, end=dict(line=1, character=26)), newText="")
i = len(prefix)
repaired = source[:i] + edit["newText"] + source[i+1:]
assert repaired == prefix + "\r\n"
wrong = dict(line=0, character=0)
_, _, repeat, missed, next_rev, stale, valid, again = session(
    action(diag), action(diag, dict(start=wrong, end=wrong)),
    change(2, source + "\n"), action(diag), change(3, repaired), action(diag))
assert repeat["result"] == [fix]
assert missed["result"] == stale["result"] == again["result"] == []
assert diagnostic(next_rev)["code"] == "E003" and valid["params"]["diagnostics"] == []
for text, code in [('ioDirectory(".")', "E020"),
                   ('STAY HERE DATA, _ = ioDirectory(".")', "E020"),
                   ('TALK TO THE HAND 1; TALK TO THE HAND 2', "E003"),
                   ('TALK TO THE HAND 1;\n    ioDirectory(".")', "E003")]:
    update = change(2, "IT'S SHOWTIME\n    " + text)
    item = diagnostic(session(update)[-1])
    assert item["code"] == code and session(update, action(item))[-1]["result"] == []
path.write_bytes(repaired.encode())
assert subprocess.check_output([compiler, "run", path]) == "😀\n".encode()
PY
if test -f "$d/missing"; then
    echo 'RED: textDocument/codeAction returned Method not found for the trailing semicolon at E003'
    exit 1
fi
