"""Exercise native function attribution, including releases across calls."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

compiler = Path(sys.argv[1]).resolve()
example = Path("examples/profiling/main.arn")
expected = Path("tests/output/profiling.txt")


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p)
    return p


def build(text):
    source.write_text(text)
    assert not run(compiler, "build", source, "-o", binary, "--profile").stderr


def profile(output):
    p = run(binary)
    assert p.stdout == output, p
    report = json.loads(p.stderr)
    assert report["interval_us"] == 1000
    rows = report["functions"]
    assert all(r["file"] == str(source) for r in rows)
    return rows


with TemporaryDirectory() as folder:
    source = Path(folder) / 'a "quoted" file.arn'
    binary = Path(folder) / "instrumented"
    plain = Path(folder) / "plain"
    build("""LEARN IT WELL DUP(S: string) string
    TAKE IT BACK string.concat(S, S)

LEARN IT WELL BOTH() string
    STAY HERE A = DUP("a")
    STAY HERE B = DUP("b")
    TAKE IT BACK string.concat(A, B)

IT'S SHOWTIME
    TALK TO THE HAND BOTH()
""")
    a, b, entry = profile(b"aabb\n")
    assert (a["allocations"], a["peak_live_bytes"]) == (2, 54)
    assert (b["allocations"], b["peak_live_bytes"]) == (1, 29)
    assert entry["allocations"] == 0

    build("""IT'S SHOWTIME
    TALK TO THE HAND 0
""")
    entry, = profile(b"0\n")
    assert entry["allocations"] == entry["peak_live_bytes"] == 0

    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1 / 0\n")
    assert b"E012: division by zero" in run(
        compiler, "build", source, "-o", binary, "--profile", status=1).stderr
    build("""IT'S SHOWTIME
    LIQUID METAL ZERO = 0
    TALK TO THE HAND 1 / ZERO
""")
    p = run(binary, status=1)
    assert p.stderr == b"line 3: division by zero\n", p
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1 + AFFIRMATIVE\n")
    error = run(compiler, "check", source, status=1)
    assert run(compiler, "build", source, "-o", binary, "--profile", status=1).stderr == error.stderr
    assert run(compiler, "build", source, "--profile", "--profile", status=2).stderr.startswith(b"usage:")

    build(example.read_text())
    run(compiler, "fmt", source, "--check")
    output = expected.read_bytes()
    profile(output)
    run(compiler, "build", source, "-o", plain)
    times = {plain: [], binary: []}
    for i in range(10 if "--measure" in sys.argv else 1):
        for exe in list(times)[::1 if i % 2 else -1]:
            start = perf_counter_ns()
            p = run(exe)
            elapsed = (perf_counter_ns() - start) / 1e6
            assert p.stdout == output
            if exe == binary:
                rows = json.loads(p.stderr)["functions"]
                assert rows[0]["cpu_samples"] > 0 and rows[1]["allocations"] == 100000
            else:
                assert not p.stderr
            if i:
                times[exe].append(elapsed)
    if "--measure" in sys.argv:
        for exe, samples in times.items():
            print(exe.name, median(samples), samples)
