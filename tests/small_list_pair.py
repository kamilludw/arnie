"""Compare release builds of a repeated short-list workload on two compilers."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time


def compare(root, n):
    rounds = min(200000, 1600000 // max(1, n))
    source = root / "grow.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < {rounds}
        LIQUID METAL XS: [int] = []
        REPEAT list.length(XS) < {n}
            XS = list.append(XS, I + list.length(XS))
        REPEAT X in XS
            TOTAL += X
        I += 1
    TALK TO THE HAND TOTAL
""")
    expected = n * rounds * (rounds + n - 2) // 2
    samples = {}
    for i, compiler in enumerate(sys.argv[1:]):
        exe = root / f"app{i}"
        subprocess.run([compiler, "build", source, "-o", exe, "--release"], check=True)
        samples[exe] = []
    for trial in range(10):
        for exe in list(samples)[::1 if trial % 2 else -1]:
            start = time.monotonic_ns()
            result = subprocess.run([exe], capture_output=True, check=True, timeout=30)
            ms = (time.monotonic_ns() - start) / 1e6
            assert result.stdout == f"{expected}\n".encode() and not result.stderr, result
            if trial:
                samples[exe].append(ms)
    for exe, times in samples.items():
        mid = median(times)
        mad = median(abs(t - mid) for t in times)
        print(n, rounds, exe.name, f"{mid:.4f}", f"{mad:.4f}", times, flush=True)


if len(sys.argv) != 3:
    sys.exit("usage: small_list_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    for size in [0, 1, 2, 3, 4, 7, 8, 16, 128]:
        compare(Path(folder), size)
