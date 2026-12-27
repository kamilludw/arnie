#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
python3 - "$1" <<'PY' || exit 2
import json
from pathlib import Path
import subprocess
import sys

path = Path("main.arn")
entry = "IT'S SHOWTIME\n    STAY HERE "
server = """DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    STAY HERE _, ISSUE = ioHttpStop(ID)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK bytes.encode("stop failed")
    TAKE IT BACK bytes.encode(PATH)

IT'S SHOWTIME
    STAY HERE SERVER = 0
    STAY HERE N, ERR = ioHttpServe(SERVER, 2, 10, 2000, REPLY)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N
"""
def check(source, success=False):
    path.write_text(source)
    r = subprocess.run([sys.argv[1], "check", path, "--json"], capture_output=True)
    if success:
        assert r.returncode == 0 and not r.stderr and json.loads(r.stdout)["errors"] == [], r
        return
    assert r.returncode == 1 and not r.stdout, r
    d = json.loads(r.stderr)
    assert d["version"] == 2 and d["file"] == str(path), d
    return d["code"], source.encode()[d["start"]:d["end"]].decode(), d["message"], d["suggestion"]

check(server, True)
check(entry + 'A = string.cut("x", "=")\n    TALK TO THE HAND list.length(A)\n', True)
check(entry + 'A = map.length({"x": 1})\n    TALK TO THE HAND A\n', True)
check(entry + 'A = bytes.length(bytes.encode("x"))\n    TALK TO THE HAND A\n', True)
assert check(entry + "A = badName()\n") == ("E004", "badName", "expected SCREAMING_SNAKE_CASE, try BAD_NAME", None)

def naming(name, suggestion):
    return "E004", name, "expected SCREAMING_SNAKE_CASE, try " + suggestion, None

def unknown(name):
    return "E019", name, "unknown built-in call", "Check the built-in name in the library reference."

def single(name):
    return "E021", name, "built-in returns one result", "Bind the result to one name or _."

arity = "Match the argument count to the signature."
cases = [
    (entry + "A, B = ioMissing(0)\n", naming("ioMissing", "IO_MISSING"), unknown("ioMissing")),
    (entry + 'A = map.get({"x": 1}, "x")\n', naming("map", "MAP"), unknown("map.get")),
    (entry + 'A = string.missing("x")\n', ("E004", "", "expected a built-in call", None), unknown("string.missing")),
    (entry + 'A, B = string.cut("x", "=")\n', naming("string", "STRING"), single("string.cut")),
    (entry + 'A, B = bytes.length(bytes.encode("x"))\n',
     ("E021", "", "expected bytes.readVarint or bytes.readScalar", arity), single("bytes.length")),
    (server.replace("2000, ", ""), ("E007", "REPLY", "unknown local", "Declare the name in this scope before using it."),
     ("E021", "ioHttpServe", "too few arguments", arity)),
]
red = []
for source, old, new in cases:
    actual = check(source)
    if actual == old:
        red.append(new[1])
    elif actual != new:
        raise ValueError((source, actual, new))
if red:
    Path("red").write_text("RED: misleading built-in diagnostics for " + ", ".join(red) + "\n")
PY
if [ -f red ]; then
    cat red || exit 2
    exit 1
fi
