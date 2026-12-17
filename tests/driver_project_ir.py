"""Translate both compiler roots with verified IR and exercise the linked driver."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0):
    result = subprocess.run(args, capture_output=True, timeout=120)
    assert result.returncode == status, (args, result.returncode, result.stderr[:500])
    assert not (result.stdout if status else result.stderr), (args, result.stderr[:500])
    return result.stderr if status else result.stdout


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    a = sys.argv[1]
    source = d / "sample.arn"
    source.write_text("""LEARN IT WELL driverMark() int
    TAKE IT BACK 9

LEARN IT WELL local() int
    TAKE IT BACK driverMark()

IT'S SHOWTIME
    TALK TO THE HAND local()
""")
    c = d / "sample.c"
    c.write_bytes(run(a, "driver-project-ir", source))
    run("cc", "-std=c17", c, "-o", d / "sample")
    assert run(d / "sample") == b"9\n"

    scanner = d / "scanner.c"
    driver = d / "driver.c"
    scanner.write_bytes(run(a, "scanner-ir", "src/scanner.arn"))
    driver.write_bytes(run(a, "driver-project-ir", "src/driver.arn"))
    cc = ["cc", "-std=c17", *sys.argv[2:]]
    for unit, name in [(scanner, "tokens"), (driver, "driver")]:
        flags = ["-include", "src/native.h"] if unit == driver else []
        run(*cc, *flags, "-Dmain=arnie_" + name, "-c", unit, "-o", unit.with_suffix(".o"))

    # Rebuild both translations without linking any handwritten compiler passes.
    isolated = d / "isolated"
    run(*cc, "tests/scanner_host.c", d / "scanner.o", "-o", isolated)
    args = ["scanner-ir", ".", "src/scanner.arn"]
    for file in sorted(Path("src/syntax").glob("*.arn")):
        args.extend(["syntax", file])
    assert run(isolated, *args) == scanner.read_bytes()
    assert run(isolated, "driver-project-ir", ".", "src/driver.arn") == driver.read_bytes()

    linked = d / "linked"
    run(*cc, "-DARNIE_TOKENS", "src/arnie.c", d / "scanner.o", d / "driver.o", "-o", linked)
    assert run(linked, "driver-project-ir", "src/driver.arn") == driver.read_bytes()
    assert run(linked, "scanner-ir", "src/scanner.arn") == scanner.read_bytes()
    assert run(linked, "fmt-driver", "src/driver.arn") == Path("src/driver.arn").read_bytes()
    run(sys.executable, "tests/driver.py", linked)
    for command in [(), ("run", source, "extra"), ("driver-project-ir", source, "--json")]:
        assert run(linked, *command, status=2) == run(a, *command, status=2)
    source.write_text("IT'S SHOWTIME\n  TALK TO THE HAND \"answer {21+21}\"\n")
    formatted = run(linked, "fmt", source, "--stdout")
    assert formatted == b"IT'S SHOWTIME\n    TALK TO THE HAND \"answer {21 + 21}\"\n"
    source.write_bytes(formatted)
    assert run(linked, "fmt", source, "--stdout") == formatted
    run(linked, "build", source, "-o", d / "out")
    assert run(d / "out") == run(linked, "run", source) == b"answer 42\n"
    assert run(linked, "test", "examples/testing.arn", "--json") == run(a, "test", "examples/testing.arn", "--json")
    for expr in ["driverMark(", "driverMark(NEGATIVE)", "driverMark()", "unknown"]:
        source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + expr + "\n")
        error = run(linked, "driver-project-ir", source, status=1)
        assert error and error == run(a, "check-driver", source, status=1)
        assert run(linked, "check", source, "--json", status=1) == run(a, "check", source, "--json", status=1)
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND driverMark(1)\n")
    assert b"driverMark(" in run(linked, "driver-project-ir", source)
    for command in ["scanner-ir", "check-arnie", "check", "emit-ir", "emit-c"]:
        assert run(linked, command, source, status=1)
