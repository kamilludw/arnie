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
read = Path("examples/returns.arn").read_text().split("LEARN IT WELL answer")[0]
call = read + entry + "STAY HERE data, err = fetch(AFFIRMATIVE)\n    "
effects = "DO IT LEARN IT WELL log(n: int) void\n    TALK TO THE HAND n\n    TAKE IT BACK\n"
cases.extend([
    (call + "STAY HERE _ = err", "E020"),
    (call + "WHAT IF THIS IS A DREAM AFFIRMATIVE\n        WHAT IF THIS IS A DREAM err == NO CHANCE\n            TALK TO THE HAND data", "E020"),
    (call + "WHAT IF THIS IS A DREAM err == NO CHANCE\n        TALK TO THE HAND data", None),
    (read + entry + "STAY HERE data, _ = fetch(AFFIRMATIVE)", "E020"),
    (effects + "LEARN IT WELL f() void\n    log(3)\n    TAKE IT BACK\n" + valid, "E018"),
    ("DO IT LEARN IT WELL f() void\n    f()\n    TAKE IT BACK\n" + valid, "E023"),
    (entry + "STAY HERE n: int = NO CHANCE\n    TALK TO THE HAND n", "E010"),
    (entry + "TALK TO THE HAND AFFIRMATIVE + 1", "E010"),
    (entry + "TALK TO THE HAND AFFIRMATIVE + NEGATIVE", "E010"),
    (match + "        Yes\n            TAKE IT BACK 0\n" + valid, "E009"),
    (match + "        No\n            TAKE IT BACK 0\n    TAKE IT BACK 2\n" + valid, "E015"),
    ("LEARN IT WELL f() int\n    TAKE IT BACK\n" + valid, "E022"),
    (entry + "LIQUID METAL x: int? = 1\n    WHAT IF THIS IS A DREAM x != NO CHANCE\n        x = NO CHANCE\n        TALK TO THE HAND x", "E010"),
])
for body, code in [("TAKE IT BACK NO CHANCE", "E010"), ("TAKE IT BACK 1, 2", "E022"),
                   ("TAKE IT BACK !1", "E010"), ("ABORT MISSION", "E016"),
                   ("TAKE IT BACK AFFIRMATIVE + NEGATIVE", "E010")]:
    cases.append(("LEARN IT WELL f() int\n    " + body + "\n" + valid, code))
cases.extend([
    (identity + entry + "f(1)", "E020"),
    (read + entry + "fetch(AFFIRMATIVE)", "E020"),
    (entry + "STAY HERE x = 1\n    x = 2\n    TALK TO THE HAND x", "E013"),
    (entry + "LIQUID METAL x = 1\n    x = 2\n    TALK TO THE HAND x", None),
])
for example in ["returns", "optional", "match", "resolution"]:
    cases.append((Path("examples", example + ".arn").read_text(), None))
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
