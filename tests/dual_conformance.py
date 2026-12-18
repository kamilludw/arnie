"""Pin actual execution and rejection under the selected grammar."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check_spelling(compiler):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp, "nested.arn")
        original = b"""IT'S SHOWTIME\r
    TALK TO THE HAND "text {oldName}"\r
"""
        source.write_bytes(original)
        p = subprocess.run([*compiler, "typecheck", source], capture_output=True, timeout=20)
        assert p.returncode == 1 and not p.stdout, (p.returncode, p.stderr)
        error = json.loads(p.stderr)
        assert error["code"] == "E004" and original[error["start"]:error["end"]] == b"oldName"


def exercise(binary, standalone):
    binary, standalone = Path(binary).resolve(), Path(standalone).resolve()
    script = [sys.executable, "-B", "src/conformance.py"]
    upper = "--names=uppercase"
    dual = [binary, upper, "conformance"]

    def run(*args, status=0):
        result = subprocess.run(args, capture_output=True, timeout=90)
        assert result.returncode == status, (args, result.returncode, result.stderr[:220], result.stdout[:220])
        if status == 2:
            assert result.stderr and not result.stdout
            return
        assert not result.stderr, result.stderr
        return json.loads(result.stdout)

    expected = {"cases": 12, "divergences": []}
    assert run(*dual) == expected
    assert run(*script, upper, binary) == expected
    assert run(standalone, "conformance") == expected
    assert run(*dual, standalone) == expected
    candidate = "--candidate-names=uppercase"
    assert run(*dual, candidate, binary) == expected
    assert run(*script, upper, binary, candidate, binary) == expected
    mismatch = run(*dual, "--candidate-names=legacy", binary, status=1)
    assert any(row["case"] == "call" and row["phase"] == "run"
               and row["differences"]["status"] == [0, 1] for row in mismatch["divergences"])
    run(*dual, candidate, status=2)
    run(*dual, "--candidate-names=unknown", binary, status=2)
    check_spelling([binary, upper])
    check_spelling([standalone])
    legacy = {"cases": 11, "divergences": []}
    assert run(binary, "--names=legacy", "conformance") == legacy
    assert run(*script, "build/arnie") == legacy
    for args in [(*dual, "absent compiler"), (*dual, standalone, standalone),
                 (*script, "--names=unknown", binary)]:
        run(*args, status=2)

    with tempfile.TemporaryDirectory() as tmp:
        trace = Path(tmp, "trace")
        double = Path(tmp, "external candidate")
        double.write_text(f"""#!/usr/bin/env python3
from pathlib import Path
import json, subprocess, sys
action, name, *rest = sys.argv[1:]
p = subprocess.run([{str(standalone)!r}, *sys.argv[1:]], capture_output=True)
with open({str(trace)!r}, "a") as out:
    print(json.dumps([action, name, Path(name).read_text(), p.returncode,
                      p.stdout.decode(), p.stderr.decode()]), file=out)
if action == "typecheck" and name == "spelling.arn":
    sys.exit(0)
sys.stdout.buffer.write(p.stdout)
sys.stderr.buffer.write(p.stderr)
if action == "run" and name == "call.arn":
    sys.exit(37)
if action == "fmt" and name == "optional.arn":
    print("extra")
sys.exit(p.returncode)
""")
        double.chmod(0o755)
        report = run(*dual, double, status=1)
        changes = {(r["case"], r["phase"]): r["differences"] for r in report["divergences"]}
        assert changes.pop(("call", "run")) == {"status": [0, 37]}
        formatted, changed = changes.pop(("optional", "fmt"))["stdout"]
        assert changed == formatted + "extra\n"
        rejection = changes.pop(("spelling", "check"))
        assert rejection["status"] == [1, 0] and rejection["diagnostic"][0]["code"] == "E004"
        assert not changes, changes
        rows = [json.loads(line) for line in trace.read_text().splitlines()]
        checks = {name: (source, rc, error) for phase, name, source, rc, _, error in rows
                  if phase == "typecheck"}
        assert len(checks) == 12
        assert "TWICE(N: int)" in checks["call.arn"][0]
        for case, code in [("guard", "E010"), ("pure", "E018"), ("match", "E024"),
                           ("bad-type", "E010"), ("seed-53", "E010"), ("spelling", "E004")]:
            source, rc, err = checks[case + ".arn"]
            error = json.loads(err)
            assert rc == 1 and error["code"] == code, (case, err)
            if case == "spelling":
                assert source[error["start"]:error["end"]] == "oldName"
        runs = {name: (rc, out, err) for phase, name, _, rc, out, err in rows if phase == "run"}
        assert runs == {"call.arn": (0, "42\n", ""), "optional.arn": (0, "42\n", ""),
                        "overflow.arn": (1, "", "line 2: integer overflow\n"),
                        "seed-17.arn": (0, "130\n", ""), "seed-31.arn": (0, "182\n", ""),
                        "seed-41.arn": (0, "248\n", "")}, runs
        assert [name for phase, name, *_ in rows if phase == "fmt"] == list(runs)
        assert run(*script, upper, binary, double, status=1) == report


if __name__ == "__main__":
    exercise(*sys.argv[1:])
