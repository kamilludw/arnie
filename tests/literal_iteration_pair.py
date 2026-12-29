"""Measure generated requests separately from validated alternating release runs."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import measure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def fixture(kind, n):
    values = "[2, 3, 2]" if kind == "constant" else "[N, N + 1, N]"
    setup = ""
    if kind == "stored":
        setup = f"        STAY HERE XS = {values}\n"
        values = "XS"
    total = n * 7 if kind == "constant" else 3 * n * (n - 1) // 2 + n
    return f"""IT'S SHOWTIME
    LIQUID METAL N = 0
    LIQUID METAL SUM = 0
    REPEAT N < {n}
{setup}        REPEAT X in {values}
            SUM += X
        N += 1
    TALK TO THE HAND SUM
""", f"{total}\n".encode()


if len(sys.argv) != 3:
    sys.exit("usage: literal_iteration_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    for kind in ("constant", "computed", "stored"):
        binaries = []
        for index, compiler in enumerate(sys.argv[1:]):
            program, expected = fixture(kind, 4096)
            path.write_text(program)
            observation = measure(compiler, path, expected)
            print(kind, compiler, "requests, peak, retained", observation)
            program, expected = fixture(kind, 1048576)
            path.write_text(program)
            code = subprocess.check_output([compiler, "emit-c", path])
            run([compiler, "emit-c", path], code)
            exe = path.with_name(f"run{index}")
            run([compiler, "build", path, "-o", exe, "--release"], b"")
            run([exe], expected)
            print(kind, "generated C", len(code), "executable", exe.stat().st_size)
            binaries.append(exe)
        samples = [[], []]
        for pair in range(9):
            for i in (pair % 2, 1 - pair % 2):
                samples[i].append(run([binaries[i]], expected))
        before, after = map(stats, samples)
        print(kind, before, after, "warning", slow(before, after))
