"""Time identical insertion and lookup programs on two compilers."""
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def compare(root, n, compilers):
    source = root / "pair.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL m: {{string: int}} = {{}}
    REPEAT map.length(m) < {n}
        m = map.put(m, "{{map.length(m)}}", map.length(m))
    LIQUID METAL total = 0
    REPEAT key, value in m
        STAY HERE found = m[key]
        WHAT IF THIS IS A DREAM found != NO CHANCE
            WHAT IF THIS IS A DREAM found == value
                total += 1
    TALK TO THE HAND total
""")
    samples = {}
    for i, compiler in enumerate(compilers):
        exe = root / str(i)
        subprocess.run([compiler, "build", source, "-o", exe], check=True)
        samples[exe] = []
    for r in range(10):
        for exe in list(samples)[::1 if r % 2 else -1]:
            start = time.perf_counter_ns()
            p = subprocess.run([exe], capture_output=True, check=True, timeout=60)
            elapsed = (time.perf_counter_ns()-start)/1e6
            assert p.stdout == f"{n}\n".encode() and not p.stderr
            if r:
                samples[exe].append(round(elapsed, 4))
    for times in samples.values():
        print(n, times, statistics.median(times))


with tempfile.TemporaryDirectory() as directory:
    for size in (1000, 10000, 100000):
        compare(Path(directory), size, sys.argv[1:])
