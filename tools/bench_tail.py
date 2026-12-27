"""Compare checked string-list drains on the previous and current native drivers."""
import json
from pathlib import Path
import sys
import tempfile

from bench import run, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from list_tail import measure


def pair(root, drivers, n):
    results = {"size": n}
    samples = {}
    for label, compiler in drivers:
        code, expected, copied, releases = measure(compiler, root / "main.arn", n)
        extra = n*(n-1)//2 if label == "baseline" else 0
        if (copied, releases) != (8*extra, 2*n + extra):
            raise ValueError((label, n, copied, releases))
        unit = root / "main.c"
        unit.write_bytes(code)
        run(["cc", "-std=c17", "-O2", unit, "-o", root / label], b"")
        results[label] = {"copied_bytes": copied, "releases": releases}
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
        print(json.dumps([pair(Path(root), drivers, n) for n in (512, 1024, 2048)], indent=2))
