"""Advisory isolation, source positions, examples and optional paired timings."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

compiler = sys.argv[1]


def run(*args, status=0):
    p = subprocess.run([compiler, *args], capture_output=True)
    assert p.returncode == status, p
    if status == 0:
        assert not p.stderr, p
    return p


with tempfile.TemporaryDirectory() as d:
    source = Path(d, "main.arn")
    source.write_bytes(b"""IT'S SHOWTIME
    # STAY HERE _ = ioClose(1)
    TALK TO THE HAND string.concat("", "ok")
    TALK TO THE HAND string.concat(" ", " ")
    TALK TO THE HAND ioClose(1) == NO CHANCE
""".replace(b"\n", b"\r\n"))
    before = source.read_bytes()
    for operand in (d, source):
        result = run("vet", operand)
        assert result.stdout == f"{source}:3:22: V003: concatenating an empty string, use the other operand\n".encode(), result
    assert source.read_bytes() == before
    run("vet", source, "--stats", status=2)
    run("vet", Path(d, "missing.arn"), status=2)
    source.write_bytes(before + b"    STAY HERE X =\n")
    invalid = run("vet", source, status=1)
    assert not invalid.stdout and invalid.stderr == run("check", source, status=1).stderr

example = "examples/vet/main.arn"
assert run("fmt", example, "--stdout").stdout == Path(example).read_bytes()
assert run("run", example).stdout == Path("tests/output/vet.txt").read_bytes()
assert run("vet", example).stdout.count(b"V003:") == 1

if "--measure" in sys.argv:
    for path in (example, "src/scanner.arn"):
        commands = ["check", "vet"]
        args = ["--legacy-names"] if path == "src/scanner.arn" else []
        expected = {cmd: run(*args, cmd, path).stdout for cmd in commands}
        samples = {cmd: [] for cmd in commands}
        for i in range(9):
            for cmd in commands:
                start = time.perf_counter_ns()
                assert run(*args, cmd, path).stdout == expected[cmd]
                samples[cmd].append((time.perf_counter_ns() - start) / 1e6)
            commands.reverse()
        for cmd, values in samples.items():
            print(path, cmd, statistics.median(values), values)
