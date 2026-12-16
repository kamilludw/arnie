"""Clean build wall times and driver peak RSS for equal-sized module graphs."""
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time


def graph(root, wide):
    for i in range(16):
        folder = root / f"m{i}"
        folder.mkdir()
        dependency = "" if wide or i == 0 else f"I HAVE DETAILED FILES m{i-1}\n\n"
        value = "1" if not dependency else f"m{i-1}.value() + 1"
        (folder / "lib.arn").write_text(
            dependency + "## Sum units.\nTURN IT ON LEARN IT WELL value() int\n"
            + "".join(f"    STAY HERE _ = {j} + 1\n" for j in range(500))
            + f"    TAKE IT BACK {value}\n")
    imports = range(16) if wide else [15]
    (root / "main.arn").write_text(
        "".join(f"I HAVE DETAILED FILES m{i}\n" for i in imports)
        + "\nIT'S SHOWTIME\n    TALK TO THE HAND "
        + " + ".join(f"m{i}.value()" for i in imports) + "\n")


def sample(root, compiler, n):
    exe = root / "app"
    if exe.exists():
        exe.unlink()
    args = [compiler, "build", "main.arn", "-o", exe]
    if n:
        args += ["--jobs", str(n)]
    with tempfile.TemporaryFile() as log:
        start = time.perf_counter_ns()
        p = subprocess.Popen(args, cwd=root, stdout=log, stderr=log)
        _, status, usage = os.wait4(p.pid, 0)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        p.returncode = os.waitstatus_to_exitcode(status)
        log.seek(0)
        output = log.read()
        assert not output and p.returncode == 0, output
    result = subprocess.run([exe], capture_output=True, check=True)
    assert result.stdout == b"16\n" and not result.stderr
    return round(elapsed, 4), usage.ru_maxrss


prior, current = map(Path.resolve, map(Path, sys.argv[1:]))
for wide in (False, True):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        graph(root, wide)
        samples = {n: [] for n in (0, 1, 2, 4)}
        for i in range(10):
            for n in list(samples)[::1 if i % 2 else -1]:
                result = sample(root, current if n else prior, n)
                if i:
                    samples[n].append(result)
        for n, values in samples.items():
            times, rss = zip(*values)
            median = statistics.median(times)
            print("wide" if wide else "chain", n, times, median, round(1000/median, 2), max(rss))
