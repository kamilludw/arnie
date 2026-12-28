"""Measure the same number of checked reads in one call and in two tasks."""
from pathlib import Path
import sys
import tempfile

from shared_list_reads import kernel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


if len(sys.argv) != 3:
    sys.exit("usage: shared_list_pair.py BASELINE CANDIDATE")

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    for size in (32, 4096):
        for parallel in (False, True):
            source, expected = kernel(size, 262144 // size, parallel)
            path.write_text(source)
            binaries = []
            for i, compiler in enumerate(sys.argv[1:]):
                exe = root / f"run{i}"
                run([compiler, "build", path, "-o", exe, "--release"], b"")
                binaries.append(exe)
            samples = [[], []]
            for pair in range(10):
                for i in (pair % 2, 1 - pair % 2):
                    elapsed = run([binaries[i]], expected)
                    if pair:
                        samples[i].append(elapsed)
            before, after = map(stats, samples)
            print(size, "parallel" if parallel else "serial", before, after, "warning", slow(before, after))
