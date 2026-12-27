"""Compare verified native record reads and field returns, separately from ARC probes."""
import json
from pathlib import Path
import sys
import tempfile

from bench import run, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from record_reads import measure, workload


def pair(root, drivers, width, escape, calls):
    program, expected = workload(width, calls, escape)
    results = {"fields": width, "escape": escape, "calls": calls}
    samples = {}
    for label, compiler in drivers:
        code, retains, releases = measure(compiler, root / "main.arn", program, expected)
        owners = width + calls * escape
        if label == "baseline":
            owners += calls * width
        if (retains, releases) != (owners, owners + width):
            raise ValueError((label, width, escape, retains, releases))
        unit = root / "main.c"
        unit.write_bytes(code)
        run(["cc", "-std=c17", "-O2", unit, "-o", root / label], b"")
        results[label] = {"retains": retains, "releases": releases}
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
        print(json.dumps([pair(Path(root), drivers, width, escape, 250000)
                          for width in (1, 8, 32) for escape in (False, True)], indent=2))
