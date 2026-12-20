"""Check resolved editor requests, rename safety and cache invalidation."""
import json
import subprocess
import sys

source = """WHAT'S IN THIS BOX
    VALUE: int
    SIZE: int

LEARN IT WELL READ(VALUE: BOX) int
    TAKE IT BACK VALUE.VALUE

LEARN IT WELL NEXT(B: BOX) int
    TAKE IT BACK READ(B) + READ(B)

IT'S SHOWTIME
    TALK TO THE HAND "😀 {NEXT(BOX(VALUE = 2, SIZE = 0))}"
# VALUE
"""

doc = dict(uri="untitled:nav")
wire = bytearray()
def send(method, id=None, **params):
    request = dict(jsonrpc="2.0", method=method, params=params)
    if id is not None:
        request["id"] = id
    data = json.dumps(request).encode()
    wire.extend(b"Content-Length: %d\r\n\r\n" % len(data) + data)

def point(line, character):
    return dict(line=line, character=character)

def query(method, id, line, column, **args):
    send("textDocument/" + method, id, textDocument=doc, position=point(line, column), **args)

send("initialize", 1)
send("initialized")
send("textDocument/didOpen", textDocument=dict(doc, text=source, version=1))
query("definition", 2, 5, 18)
query("definition", 3, 5, 24)
query("references", 4, 1, 4, context=dict(includeDeclaration=False))
query("prepareCallHierarchy", 5, 8, 18)
send("callHierarchy/incomingCalls", 6, item=dict(name="READ", kind=12, uri=doc["uri"],
     selectionRange=dict(start=point(4,14), end=point(4,18))))
query("rename", 7, 1, 4, newName="SIZE")
query("rename", 8, 1, 4, newName="bad")
query("definition", 9, 1, 9)
query("definition", 10, 12, 2)
query("references", 11, 5, 17, context=dict(includeDeclaration=True))
query("rename", 12, 4, 14, newName="READ_BOX")
send("textDocument/didChange", textDocument=dict(doc, version=2), contentChanges=[dict(text="@")])
query("definition", 13, 0, 0)
send("shutdown", 14)
send("exit")
process = subprocess.run([sys.argv[1], "lsp"], input=wire, capture_output=True, check=True, timeout=20)
assert not process.stderr
data, replies = process.stdout, {}
while data:
    header, data = data.split(b"\r\n\r\n", 1)
    size = int(header.split(b":")[1])
    msg = json.loads(data[:size])
    if "id" in msg:
        replies[msg["id"]] = msg
    elif msg["params"]["version"] == 1:
        assert not msg["params"]["diagnostics"]
    data = data[size:]
def result(i):
    return replies[i]["result"]

assert result(1)["capabilities"]["callHierarchyProvider"]
assert result(2)["range"]["start"] == point(4,19)
assert result(3)["range"]["start"] == point(1,4)
assert [r["range"]["start"] for r in result(4)] == [point(5,23), point(11,35)]
assert result(5)[0]["name"] == "READ"
caller, = result(6)
assert caller["from"]["name"] == "NEXT"
assert [r["start"] for r in caller["fromRanges"]] == [point(8,17), point(8,27)]
assert replies[7]["error"]["code"] == replies[8]["error"]["code"] == -32602
assert result(9) is result(10) is result(13) is None
assert [r["range"]["start"] for r in result(11)] == [point(4,19), point(5,17)]
assert len(result(12)["changes"][doc["uri"]]) == 3
