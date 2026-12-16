"""Compare clean and incremental builds, checking every program after timing."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time


def run(folder, *args):
    p = subprocess.run(args, cwd=folder, capture_output=True, check=True, timeout=30)
    assert not p.stderr, p.stderr
    return p.stdout


def sample(compiler, cached, round_number):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "maths").mkdir()
        (root / "main.arn").write_bytes(Path("examples/cached.arn").read_bytes())
        helper = root / "maths/add.arn"
        public = root / "maths/double.arn"
        helper.write_bytes(Path("examples/maths/add.arn").read_bytes())
        public.write_bytes(Path("examples/maths/double.arn").read_bytes())
        for stage, expected in [("cold", b"12\n"), ("warm", b"12\n"),
                                      ("private", b"36\n"), ("signature", b"AFFIRMATIVE\n")]:
            if stage == "private":
                helper.write_text(helper.read_text().replace("a + b", "a * b"))
            if stage == "signature":
                public.write_text(public.read_text().replace(") int", ") bool")
                                  .replace("plus(n, n)", "plus(n, n) == 36"))
            flags = ["--cache", "cache"] if cached else []
            start = time.perf_counter_ns()
            result = run(d, compiler, "build", "main.arn", "-o", "app", *flags)
            elapsed = (time.perf_counter_ns() - start) / 1e6
            assert not result and run(d, "./app") == expected
            if cached:
                assert run(d, compiler, "explain", "main.arn", *flags) == b"hit root\nhit maths\n"
            if round_number:
                samples.setdefault((stage, cached), []).append(round(elapsed, 4))


previous, current = map(Path.resolve, map(Path, sys.argv[1:]))
samples = {}
for i in range(10):
    for cached in (bool(i % 2), not bool(i % 2)):
        sample(current if cached else previous, cached, i)
for key, times in samples.items():
    print(key, times, median(times))
