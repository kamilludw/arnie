"""Primary spans, help and unaffected user names for native builtin calls."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
entry = "IT'S SHOWTIME\n    "
arity = "Match the argument count to the signature."
one = "Bind the result to one name or _."
many = "Add a name or _ for each result."
missing = "Check the built-in name in the library reference."


def reject(statement, code, callee, hint):
    source = (entry + statement + "\n").encode()
    path.write_bytes(source)
    at = source.index(callee.encode())
    r = subprocess.run([compiler, "check", path, "--json"], capture_output=True)
    assert r.returncode == 1 and not r.stdout, r
    d = json.loads(r.stderr)
    assert (d["code"], d["start"], d["end"], d["suggestion"]) == (
        code, at, at + len(callee), hint), (source, d)
    r = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert r.returncode == 1 and not r.stdout, r
    assert code + ": " + d["message"] in r.stderr, r
    assert ("help: " + hint in r.stderr if hint else "help:" not in r.stderr), r
    assert "SCREAMING_SNAKE_CASE" not in r.stderr or code == "E004", r


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for call in ["map.get", "list.find", "set.lookup", "string.missing", "bytes.leng",
                 "int.nope", "time.today", "random.seed", "priority.put", "ioMissing"]:
        for prefix in ["", "STAY HERE A = ", "STAY HERE A, B = "]:
            reject(prefix + call + "(1)", "E019", call, missing)
    reject('STAY HERE A = string . nope ("😀")', "E019", "string . nope", missing)
    reject('TALK TO THE HAND "😀 {map.nope()}"', "E019", "map.nope", missing)

    for call in ['map.length({"x": 1})', 'string.cut("x=y", "=")', 'list.length([1])',
                 'set.length({1})', 'int.parse("1")', 'bytes.length(bytes.encode("x"))',
                 'ioClose(0)']:
        reject("LIQUID METAL A, _, B = " + call, "E021", call.split("(")[0], one)
    for call in ['map.length()', 'map.put({"x": 1}, "y")', 'list.append([1])',
                 'set.contains({1})', 'set.length()', 'list.length()', 'string.jsonWrite()', 'string.cut("a")', 'string.cut("a", "b", "c")']:
        reject("STAY HERE X = " + call, "E021", call.split("(")[0], arity)
    reject("STAY HERE A, B = ioArgument()", "E021", "ioArgument", arity)
    reject("STAY HERE A, B = ioArgument(0, 1)", "E021", "ioArgument", arity)
    reject("STAY HERE X = ioArgument(0)", "E021", "ioArgument", many)
    reject('STAY HERE X = bytes.readVarint(bytes.encode("a"), 0)', "E021", "bytes.readVarint", many)
    reject('STAY HERE X, Y = bytes.readScalar(bytes.encode("a"), 0)', "E021", "bytes.readScalar", arity)
    reject('string.cut("a", "=")', "E020", "string.cut", one)
    reject("STAY HERE ioMissing = 1", "E004", "ioMissing", None)
    reject("TALK TO THE HAND ioMissing", "E004", "ioMissing", None)
    reject("TALK TO THE HAND ionize()", "E004", "ionize", None)
    reject("TALK TO THE HAND badName()", "E004", "badName", None)
    reject("TALK TO THE HAND ABSENT()", "E019", "ABSENT", "Check the function name and declaration.")

    for call, code in [('string.cut(1, "=")', "E010"), ('string.cut', "E004"),
                       ("ioArgument(0)", "E021"), ("map.get(1)", "E019")]:
        source = entry + "STAY HERE A = " + call + "\n"
        path.write_text(source)
        for command in [["emit-c", path], ["fmt", path, "--stdout"], ["fmt", path]]:
            r = subprocess.run([compiler, *command], capture_output=True, text=True)
            assert r.returncode == 1 and not r.stdout and code in r.stderr, r
            assert path.read_text() == source
    path.write_text("""LEARN IT WELL ioMissing() int
    TAKE IT BACK 42

IT'S SHOWTIME
    TALK TO THE HAND ioMissing()
""")
    assert subprocess.check_output([compiler, "--legacy-names", "run", path]) == b"42\n"
    compat = dict(os.environ, ARNIE_NAMES="compat")
    assert subprocess.check_output([compiler, "run", path], env=compat) == b"42\n"
