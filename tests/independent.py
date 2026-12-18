"""Exercise the actual opt-in link against mixed compiler observations and golden outputs."""
from pathlib import Path
import subprocess
import sys
import tempfile

mixed, independent = sys.argv[1:]


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=120)
    assert p.returncode == status and not (p.stdout if status else p.stderr), (args, p.returncode, p.stderr[:500])
    return p.stderr if status else p.stdout


assert run(independent, "--build-info") == b"driver=arnie scanner=arnie checker=arnie emitter=arnie\n"
for action, path in [("scanner-ir", "src/scanner.arn"), ("driver-project-ir", "src/driver.arn")]:
    assert run(independent, action, path) == run(mixed, action, path)
assert run(independent, "fmt-driver", "src/driver.arn") == Path("src/driver.arn").read_bytes()
for path in sorted(Path("examples").glob("*.arn")):
    run(independent, "check", path)
    assert run(independent, "fmt", path, "--stdout") == run(mixed, "fmt", path, "--stdout")
    if path.name == "interfaces.arn":
        assert b"unsupported IR declaration" in run(independent, "scanner-ir", path, status=1)
        assert run(independent, "emit-c", path) == run(mixed, "emit-ir", path)
    else:
        assert run(independent, "emit-c", path) == run(mixed, "scanner-ir", path)
    assert run(independent, "run", path) == Path("tests/output", path.stem + ".txt").read_bytes()
assert run(independent, "run", "examples/arguments.arn", "--", "abc") == b"abc\n"
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, "sample.arn")
    path.write_text("IT'S SHOWTIME\n  TALK TO THE HAND 21+21\n")
    preview = run(independent, "fmt", path, "--stdout")
    assert preview == b"IT'S SHOWTIME\n    TALK TO THE HAND 21 + 21\n"
    path.write_bytes(preview)
    assert run(independent, "fmt", path, "--stdout") == preview
    run(independent, "fmt", path, "--check")
    assert run(independent, "build", path, "-o", path, status=2)
    assert path.read_bytes() == preview
    for body in ("STAY HERE x =", "TALK TO THE HAND missing", "STAY HERE x: int = NEGATIVE",
                 "TALK TO THE HAND driverMark(1)"):
        path.write_text("IT'S SHOWTIME\n    " + body + "\n")
        diagnostic = run(mixed, "check-arnie", path, status=1)
        assert diagnostic
        for action in ["check", "build", "emit-c", "run"]:
            assert run(independent, action, path, status=1) == diagnostic
    for args in [(), ("run", path, "extra"), ("check", path, "--bogus"), ("build", path, "-o")]:
        assert run(independent, *args, status=2).startswith(b"usage:")

    dependency = Path(tmp, "lib")
    dependency.mkdir()
    helper = dependency / "helper.arn"
    path.write_text("I HAVE DETAILED FILES lib\nIT'S SHOWTIME\n    TALK TO THE HAND lib.answer()\n")
    valid = "## Answer.\nTURN IT ON LEARN IT WELL answer() int\n    TAKE IT BACK 42\n"
    helper.write_text(valid)
    assert run(independent, "run", path) == b"42\n"
    for action in ["ir", "ir-opt", "emit-ir"]:
        assert run(independent, action, path) == run(mixed, action, path)
    for source in [valid[11:], valid.replace("TURN IT ON ", ""), "I HAVE DETAILED FILES lib\n" + valid,
                   valid.replace("42", "NEGATIVE"), valid.replace("42", "1 +"), valid.replace("42", "missing")]:
        helper.write_text(source)
        diagnostic = run(mixed, "check-arnie", path, status=1)
        assert diagnostic
        for action in ["check", "run", "ir", "ir-opt", "emit-ir", "scanner-ir", "emit-c"]:
            assert run(independent, action, path, status=1) == diagnostic
