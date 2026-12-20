"""Shared managed arguments through task frames and worker stripes."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = """WHAT THE HELL ARE YOU RESULT
    OK(int)

LEARN IT WELL RUN(S: string) RESULT
    TAKE IT BACK RESULT.OK(string.length(S))

LEARN IT WELL READ(TABLE: {string: string}) int
    STAY HERE COPY = map.put(TABLE, "b", "y")
    TAKE IT BACK map.length(COPY)

IT'S SHOWTIME
    STAY HERE N = 7
    STAY HERE S = "{N}"
    STAY HERE RESULTS = task.workers([S, S], 2, RUN)
    TALK TO THE HAND RESULTS[1] == RESULT.OK(1)
    LIQUID METAL TABLE = {"a": S}
    HE HAD TO SPLIT
        STAY HERE A = READ(TABLE)
        STAY HERE B = READ(TABLE)
    TABLE = map.put(TABLE, "b", "z")
    TALK TO THE HAND A + B + map.length(TABLE)
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(source)
    body = subprocess.check_output([compiler, "emit-c", path], text=True)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = path.with_suffix(".c")
    exe = path.with_suffix("")
    c.write_text(body)
    subprocess.run(["cc", "-std=c17", "-pthread", "-fsanitize=thread", c, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True, timeout=15)
    assert p.stdout == "AFFIRMATIVE\n6\n" and not p.stderr, p

    path.write_text("""LEARN IT WELL CALL(F: () => int) int
    TAKE IT BACK F()

LEARN IT WELL RUN(XS: [string]) int
    LIQUID METAL LOCAL = XS
    TAKE IT BACK CALL(() int => list.length(LOCAL))

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE N = RUN(["x"])
    TALK TO THE HAND N
""")
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E010: cannot capture a mutable local" in p.stderr, p

example = Path("examples/tasks/sharing.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/sharing.txt").read_bytes()
