"""Check native deterministic runs, including task modes and failed case cleanup."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import statistics

compiler = Path(sys.argv[1]).resolve()
example = Path("examples/tasks/deterministic.arn").resolve()
expected = Path("tests/output/deterministic.txt").read_text()
flag = "--deterministic"


def run(*args, code=0, env=None):
    p = subprocess.run(args, text=True, capture_output=True, timeout=15, cwd=root, env=env)
    assert p.returncode == code, p
    return p


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    src = root / "case.arn"
    src.write_text("""COME OVER AND FIND OUT "boundary"
    STAY HERE H = task.deadline(9223372036854775807)
    STAY HERE ZERO = task.wait(H, 0)
    NO FEAR ZERO != NO CHANCE && ZERO
    NO FEAR task.wait(H, -1) == NO CHANCE
    STAY HERE OK = task.wait(H, 5)
    NO FEAR OK != NO CHANCE && OK
    NO FEAR task.wait(H, 9223372036854775807) == NO CHANCE
    STAY HERE PAST = task.deadline(2)
    STAY HERE LATE = task.wait(PAST, 1)
    NO FEAR LATE != NO CHANCE && !LATE
    STAY HERE _, _, _, ERR = ioRunTimed(["/bin/sleep", "1"], [], 0, 10)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        NO FEAR ERR == IoError.Timeout
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE WALL = time.wall()
    NO FEAR WALL != NO CHANCE && WALL == 5
""")
    p = run(compiler, "test", src, flag)
    assert p.stdout == "PASS boundary\n1 passed, 0 failed\n" and not p.stderr, p
    run(compiler, "test", src, flag, "--json", code=2)
    run(compiler, "run", src, flag, code=2)
    src.write_text(src.read_text().replace("wait(H, 0)", "wait(H, NEGATIVE)"))
    assert "E010" in run(compiler, "test", src, flag, code=1).stderr

    src.write_text("""LEARN IT WELL NOW() int?
    TAKE IT BACK time.wall()

COME OVER AND FIND OUT "pure"
    NO FEAR NOW() != NO CHANCE
""")
    assert "E018" in run(compiler, "test", src, flag, code=1).stderr

    src.write_text("""COME OVER AND FIND OUT "failure"
    STAY HERE DIR, FOUND, ERR = ioLookupEnv("TMPDIR")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        NO FEAR FOUND
        TALK TO THE HAND DIR
    STAY HERE ISSUE = ioWrite("artifact", bytes.encode("cleanup"))
    NO FEAR ISSUE == NO CHANCE
    NO FEAR NEGATIVE
""")
    p = run(compiler, "test", src, flag, code=1)
    assert "expected AFFIRMATIVE" in p.stdout and not p.stderr, p
    scratch = Path(p.stdout.splitlines()[-2])
    assert scratch.is_absolute() and not scratch.exists() and not (root / "artifact").exists()

    assert run(compiler, "fmt", example, "--stdout").stdout == example.read_text()
    assert run(compiler, "run", example).stdout == "2\n"
    # Replay the generated case directly so its task trace is observable.
    wrapper = root / "cc"
    wrapper.write_text('#!/bin/sh\ntee "$COPY" | "$REAL_CC" "$@"\n')
    wrapper.chmod(0o700)
    c = root / "test.c"
    env = dict(os.environ, COPY=str(c), REAL_CC=shutil.which("cc"),
               PATH=str(root) + os.pathsep + os.environ["PATH"])
    p = run(compiler, "test", example, flag, env=env)
    assert p.stdout == expected and not p.stderr, p
    exe = root / "test"
    run("cc", "-std=c17", "-O2", c, "-o", exe)
    trace = run(exe, "0", env=dict(os.environ, ARNIE_TASK_TRACE="1")).stderr
    starts = [line for line in trace.splitlines() if line.startswith("task start")]
    assert starts == ["task start 1 0 call inline", "task start 2 0 call inline",
                      "task start 3 0 producer pull"], trace

    if "--measure" in sys.argv:
        for n in [1, 10]:
            prefix, cases = example.read_text().split("IT'S SHOWTIME")[0].split("COME OVER", 1)
            src.write_text(prefix + ("COME OVER" + cases) * n)
            samples = []
            for _ in range(10):
                start = time.perf_counter_ns()
                p = run(compiler, "test", src, flag)
                samples.append((time.perf_counter_ns() - start) / 1e6)
                assert p.stdout == "PASS timeout\nPASS fresh case\n" * n + f"{2*n} passed, 0 failed\n"
                assert not p.stderr
            print(2*n, statistics.median(samples[1:]), "ms")
