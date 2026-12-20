"""Exercise independent buffers, atomic edit ordering and compiler name sites."""
import json
import subprocess
import sys

def frame(method, id=None, **params):
    request = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        request["id"] = id
    data = json.dumps(request).encode()
    return b"Content-Length: %d\r\n\r\n" % len(data) + data

source = """LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N * 2

IT'S SHOWTIME
    TALK TO THE HAND "😀 {DOUBLE(21)}"
"""
a, b = dict(uri="untitled:a"), dict(uri="untitled:b")
def pos(column):
    return dict(line=4, character=column)

def insert(column, text):
    return dict(range=dict(start=pos(column), end=pos(column)), text=text)

wire = b"".join([
    frame("initialize", 1),
    frame("initialized"),
    frame("textDocument/didOpen", textDocument=dict(a, text=source+"# DOUBLE\n", version=1)),
    frame("textDocument/didOpen", textDocument=dict(b, text=source.replace("21", "AFFIRMATIVE"), version=1)),
    frame("textDocument/hover", 2, textDocument=a, position=dict(line=5, character=3)),
    frame("textDocument/didChange", textDocument=dict(b, version=2), contentChanges=[
        dict(text=source.replace("DOUBLE(21)", "DO(21)").replace("\n", "\r\n")),
        insert(28, "UB"), insert(30, "LE")]),
    frame("textDocument/completion", 3, textDocument=b, position=pos(29)),
    frame("textDocument/didChange", textDocument=dict(a, version=2), contentChanges=[dict(text="@")]),
    frame("textDocument/completion", 4, textDocument=a, position=dict(line=0, character=0)),
    frame("shutdown", 5),
    frame("exit"),
])
run = subprocess.run([sys.argv[1], "lsp"], input=wire, capture_output=True, check=True, timeout=20)
assert not run.stderr
replies = []
data = run.stdout
while data:
    header, data = data.split(b"\r\n\r\n", 1)
    size = int(header.split(b":")[1])
    replies.append(json.loads(data[:size]))
    data = data[size:]
_, valid, wrong, comment, repaired, match, syntax, cleared, _ = replies
assert valid["params"]["diagnostics"] == []
assert wrong["params"]["diagnostics"][0]["code"] == "E010"
assert comment["result"] is None
assert repaired["params"] == dict(b, diagnostics=[], version=2)
assert match["result"][0]["label"] == "DOUBLE"
assert syntax["params"]["diagnostics"]
assert cleared["result"] == []
