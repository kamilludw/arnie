"""Frozen CLI suite 1. Run directly or via either native driver."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


SUCCESS = '{"version":2,"errors":[]}\n'
ENTRY = "IT'S SHOWTIME\n    "
SHOW = ENTRY + "TALK TO THE HAND "
CALC = "LEARN IT WELL CALC(N: int) int\n    TAKE IT BACK "
REJECT = [
    ("syntax", SHOW + "1;\n", ["E003", 36, 36]),
    ("type", ENTRY + "STAY HERE X: int = NEGATIVE\n", ["E010", 37, 45]),
    ("scope", SHOW + "X\n", ["E007", 35, 36]),
    ("large", SHOW + "9223372036854775808\n", ["E011", 54, 54]),
    ("pure", """LEARN IT WELL SHOW(N: int) void
    TALK TO THE HAND N
    TAKE IT BACK

IT'S SHOWTIME
    TALK TO THE HAND 1
""", ["E018", 36, 52]),
    ("guard", """WHAT THE HELL ARE YOU FAULT
    EMPTY

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE ANSWER, ERR = READ()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ANSWER
    TALK TO THE HAND ANSWER
""", ["E010", 253, 259]),
]
# Name, source, runtime stdout and stderr, canonical format if different.
ACCEPT = [
    ("max", SHOW + "9223372036854775807\n", "9223372036854775807\n", "", None),
    ("zero", CALC + "42 / N\n\n" + SHOW + "CALC(0)\n", "", "line 2: division by zero\n", None),
    ("overflow", CALC + "N + 1\n\n" + SHOW + "CALC(9223372036854775807)\n",
     "", "line 2: integer overflow\n", None),
    ("format", SHOW + "2+3*4\n", "14\n", "", SHOW + "2 + 3 * 4\n"),
]


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def observe(compiler, directory, name, source, phase):
    filename = name + ".arn"
    (directory / filename).write_bytes(source.encode())
    flags = {"check": ["--json"], "fmt": ["--stdout"], "run": []}
    child = subprocess.run([compiler, phase, filename, *flags[phase]], cwd=directory,
                           capture_output=True, timeout=30)
    if child.returncode < 0 or child.returncode == 2 or child.returncode >= 128:
        raise ValueError(f"{name} {phase} failed ({child.returncode}): {child.stderr!r}")
    result = dict(status=child.returncode, stdout=child.stdout.decode(errors="surrogateescape"),
                  stderr=child.stderr.decode(errors="surrogateescape"))
    if phase == "check":
        # Keep malformed diagnostics verbatim so they cannot count as agreement.
        stream = "stderr" if child.returncode else "stdout"
        try:
            data = json.loads(result[stream], parse_constant=reject_constant)
            if type(data["version"]) is int and data["version"] == 2:
                if child.returncode == 1:
                    code, start, end = data["code"], data["start"], data["end"]
                    if isinstance(code, str) and type(start) is type(end) is int:
                        result["diagnostic"] = [code, start, end]
                        result[stream] = ""
                elif child.returncode == 0 and data == {"version": 2, "errors": []}:
                    result[stream] = SUCCESS
        except (KeyError, TypeError, ValueError):
            pass
    return result


def suite(compiler, directory):
    divergences = []

    def compare(name, source, phase, status, stdout="", stderr="", diagnostic=None):
        expected = dict(status=status, stdout=stdout, stderr=stderr, diagnostic=diagnostic)
        actual = observe(compiler, directory, name, source, phase)
        # A valid success record belongs to the status, even on unexpected acceptance.
        if phase == "check" and actual["status"] == 0:
            expected["stdout"] = SUCCESS
        diff = {key: [value, actual.get(key)] for key, value in expected.items()
                if value != actual.get(key)}
        if diff:
            divergences.append(dict(case=name, phase=phase, differences=diff))

    for name, source, diagnostic in REJECT:
        compare(name, source, "check", 1, diagnostic=diagnostic)
    for name, source, stdout, stderr, formatted in ACCEPT:
        compare(name, source, "check", 0)
        compare(name, source, "fmt", 0, formatted or source)
        compare(name, source, "run", int(bool(stderr)), stdout, stderr)
    print(json.dumps(dict(suite=1, cases=len(REJECT) + len(ACCEPT), divergences=divergences)))
    return int(bool(divergences))


try:
    compiler = shutil.which(sys.argv[1]) if len(sys.argv) == 2 else None
    if not compiler:
        raise ValueError("expected one executable compiler")
    os.environ.pop("ARNIE_NAMES", None)
    with tempfile.TemporaryDirectory() as directory:
        sys.exit(suite(Path(compiler).absolute(), Path(directory)))
except (OSError, ValueError, subprocess.TimeoutExpired) as error:
    print("conformance:", error, file=sys.stderr)
    sys.exit(2)
