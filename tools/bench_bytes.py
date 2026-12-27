"""Compare checked byte operations on a tagged and a candidate native compiler."""
import json
from pathlib import Path
import sys
import tempfile

from bench import run, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from owned_bytes import measure, workload


def pair(root, drivers, kind, n):
    program, expected = workload(kind, n)
    results = {"kind": kind, "size": n}
    samples = {}
    for label, compiler in drivers:
        code, copied = measure(compiler, root / "main.arn", program, expected)
        baseline = n*(n+1)//2 if kind == "append" else n*n//2
        if (label == "baseline" and copied != baseline) or (label == "candidate" and copied > 2*n):
            raise ValueError((label, kind, n, copied))
        unit = root / "main.c"
        unit.write_bytes(code)
        run(["cc", "-std=c17", "-O2", unit, "-o", root / label], b"")
        results[label] = {"copied_bytes": copied}
        samples[label] = []
    for i in range(10):
        for label, _ in drivers[::1 if i % 2 else -1]:
            elapsed = run([root / label], expected)
            if i:
                samples[label].append(elapsed)
    for label, times in samples.items():
        results[label].update(stats(times))
    return results


if __name__ == "__main__":
    baseline, candidate = map(Path, sys.argv[1:])
    drivers = [("baseline", baseline.resolve()), ("candidate", candidate.resolve())]
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps([pair(Path(root), drivers, kind, n)
                          for kind in ("append", "BE", "LE") for n in (2048, 4096, 8192)], indent=2))
