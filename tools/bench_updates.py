"""Pair generated programs with and without transfer at update calls."""
import json
from pathlib import Path
import sys
import tempfile

from bench import run, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from call_updates import exercise, workload


def pair(root, drivers, kind, n):
    program, expected = workload(kind, n)
    results = {"kind": kind, "size": n}
    samples = {}
    for label, compiler in drivers:
        code, copied = exercise(compiler, root / "main.arn", program, expected, sanitize=False)
        # For power-of-two n, map growth copies 4+8+...+n/2 values.
        old = 8*(n*(n-1)//2 + (n*n if kind == "replace" else 0))
        new = 8*(n-4) if kind in ("map", "replace") else 0
        if copied != (old if label == "baseline" else new):
            raise ValueError((kind, n, label, copied))
        unit = root / "main.c"
        unit.write_bytes(code)
        run(["cc", "-std=c17", "-O2", unit, "-o", root / label], b"")
        results[label] = {"copied_bytes": copied, "c_bytes": len(code)}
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
                          for kind in ("list", "record", "map", "replace")
                          for n in (512, 1024, 2048)], indent=2))
