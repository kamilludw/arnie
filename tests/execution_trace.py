"""Trace file errors, concurrent branches and bounded reporting."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

compiler = Path(sys.argv[1]).resolve()


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=30)
    assert p.returncode == status, p
    return p


def trace(result):
    report = json.loads(result.stderr)
    assert report["dropped"] == 0
    events = report["events"]
    assert events[2]["ns"] == events[3]["ns"]
    assert all(a["ns"] <= b["ns"] for a, b in zip(events, events[1:]))
    return events[4:]


with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "main.arn"
    plain = Path(folder) / "plain"
    binary = Path(folder) / "traced"
    build = compiler, "build", source, "-o", binary, "--trace"
    source.write_text("""IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
    I GUESS NOT
        ioStatus(7)
""")
    assert not run(*build).stderr
    p = run(binary, status=7)
    assert not p.stdout
    assert [e["event"] for e in trace(p)] == ["ioRead", "return", "ioStatus", "return"]
    for bad in ("1 + AFFIRMATIVE", "1 / 0", "1 +"):
        source.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {bad}\n")
        assert run(*build, status=1).stderr == run(compiler, "check", source, status=1).stderr
    assert run(*build, "--trace", status=2).stderr.startswith(b"usage:")
    source.write_text(Path("examples/tasks/trace.arn").read_text())
    run(*build)
    p = run(binary)
    assert p.stdout == b"10\n"
    events = trace(p)
    assert [e["event"] for e in events[-2:]] == ["print", "return"]
    roots = set()
    children = []
    for task in range(1, 7):
        start, end, join = [e for e in events if e["id"] == task]
        assert end["event"] == "finish" and join["event"] == "join"
        if start["parent"]:
            children.append((start["parent"], start["event"]))
        else:
            assert start["event"] == "call"
            roots.add(task)
    assert len(roots) == 2
    assert sorted(children) == sorted((i, kind) for i in roots for kind in ("call", "producer"))

    source.write_text(Path("examples/tasks/execution.arn").read_text())
    run(compiler, "fmt", source, "--check")
    run(*build)
    run(compiler, "build", source, "-o", plain)
    output = Path("tests/output/execution.txt").read_bytes()
    times = {plain: [], binary: []}
    for i in range(10 if "--measure" in sys.argv else 1):
        for exe in list(times)[::1 if i % 2 else -1]:
            start = perf_counter_ns()
            p = run(exe)
            elapsed = (perf_counter_ns() - start) / 1e6
            assert p.stdout == output
            if exe == binary:
                assert len(trace(p)) == 8
            else:
                assert not p.stderr
            if i:
                times[exe].append(elapsed)
    if "--measure" in sys.argv:
        for exe, samples in times.items():
            print(exe.name, "median ms", median(samples))
