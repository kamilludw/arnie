"""Check bounded worker diagnostics and generated code in both native compilers."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = """WHAT THE HELL ARE YOU RESULT
    OK(int)
    BAD

LEARN IT WELL RUN(N: int) RESULT
    STAY HERE S = "{N}!"
    TAKE IT BACK RESULT.OK(string.length(S))

IT'S SHOWTIME
    STAY HERE EMPTY: [int] = []
    TALK TO THE HAND list.length(task.workers(EMPTY, 32, RUN))
    STAY HERE XS = task.workers([10, 2], 8, RUN)
    TALK TO THE HAND XS[0] == RESULT.OK(3)
    TALK TO THE HAND XS[1] == RESULT.OK(2)
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    for old, new, code in [
        ("32, RUN", "0, RUN", "E010"),
        ("32, RUN", "33, RUN", "E010"),
        ("32, RUN", "list.length(EMPTY), RUN", "E010"),
        ("32, RUN", "NEGATIVE, RUN", "E010"),
        ("32, RUN", "32", "E021"),
        ("32, RUN", "32, UNKNOWN", "E007"),
        ("LEARN IT", "DO IT LEARN IT", "E018"),
        ("[10, 2]", "2", "E010"),
        ("[10, 2]", "[NEGATIVE]", "E010"),
        ("BAD", "BAD(string)", "E010"),
        ("N: int", "N: string", "E010"),
        (") RESULT", ") RESULT?", "E010"),
        (") RESULT\n", ") int\n", "E010"),
    ]:
        case = source.replace(old, new)
        if new == ") int\n":
            case = case.replace("RESULT.OK(string.length(S))", "string.length(S)")
        path.write_text(case)
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and code in p.stderr, (new, p)
    path.write_text(source)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    body = subprocess.check_output([compiler, "emit-c", path], text=True)
    for prefix in ("", "#define ARNIE_ARC_STATS", """
#include <pthread.h>
#define pthread_create(...) 1
#define pthread_join(...) (abort(),0)
"""):
        c = path.with_suffix(".c")
        exe = path.with_suffix("")
        c.write_text(prefix + "\n" + body)
        subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", c, "-o", exe], check=True)
        p = subprocess.run([exe], capture_output=True, text=True, check=True)
        assert p.stdout == "0\nAFFIRMATIVE\nAFFIRMATIVE\n", p
        if "ARC_STATS" in prefix:
            assert "live=0 live_bytes=0" in p.stderr, p
        else:
            assert not p.stderr, p

example = Path("examples/tasks/workers.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/workers.txt").read_bytes()
