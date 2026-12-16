"""Compare primary diagnostics on the common single-file profile."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

compiler = sys.argv[1]
entry = "IT'S SHOWTIME\n    "
identity = "LEARN IT WELL f(n: int) int\n    TAKE IT BACK n\n"
enum = "WHAT THE HELL ARE YOU Flag\n    Yes\n    No\n"
match = enum + "LEARN IT WELL test(x: Flag) int\n    HOW DO I LOOK x\n        Yes\n            TAKE IT BACK 1\n"
valid = entry + "TALK TO THE HAND 1\n"
cases = [
    (identity + entry + "TALK TO THE HAND f(1)", None),
    (identity + entry + 'TALK TO THE HAND f("bad")', "E010"),
    (identity + entry + "TALK TO THE HAND f()", "E021"),
    (match + valid, "E024"),
    (match + "        No\n            TAKE IT BACK 0\n" + valid, None),
    ("LEARN IT WELL f() int\n    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        TAKE IT BACK 1\n" + valid, "E022"),
    ("LEARN IT WELL f() int\n    TAKE IT BACK NEGATIVE\n" + valid, "E022"),
    ("LEARN IT WELL f() void\n    TALK TO THE HAND 1\n    TAKE IT BACK\n" + valid, "E018"),
    ("DO IT " + identity + valid, "E023"),
    (entry + "WHAT IF THIS IS A DREAM 1\n        TALK TO THE HAND 2", "E010"),
    (entry + "STAY HERE x: int? = 1\n    TALK TO THE HAND x", "E010"),
    (entry + "STAY HERE x: int? = 1\n    WHAT IF THIS IS A DREAM x != NO CHANCE\n        TALK TO THE HAND x", None),
    (entry + "STAY HERE x: int = NEGATIVE\n    TALK TO THE HAND x", "E010"),
]
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / "input.arn"
    for source, code in cases:
        path.write_text(source + "\n")
        ref = subprocess.run([compiler, "check", path, "--json"], capture_output=True)
        assert ref.returncode == int(bool(code)), (source, ref.stderr)
        actual = subprocess.run([compiler, "typecheck", path], capture_output=True)
        assert actual.returncode == ref.returncode and not actual.stdout, (source, actual)
        if code:
            error = json.loads(ref.stderr)
            assert error["code"] == code, error
            assert json.loads(actual.stderr) == {k: error[k] for k in ("code", "start", "end")}, (source, actual, error)
        else:
            assert not actual.stderr
