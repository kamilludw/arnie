"""Compare checked, uninstrumented release binaries with separate host meters."""
from pathlib import Path
import sys
import tempfile

from small_allocations import cases, fixture, measure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: small_allocations_pair.py BASELINE CANDIDATE")

with tempfile.TemporaryDirectory() as root:
    path = Path(root) / "main.arn"
    for name in cases:
        source, expected = fixture(name, 200000)
        path.write_text(source)
        binaries, counts = [], []
        for i, compiler in enumerate(sys.argv[1:]):
            counts.append(measure(compiler, path, expected))
            exe = path.with_name(f"app{i}")
            run([compiler, "build", path, "-o", exe, "--release"], b"")
            binaries.append(exe)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(name, "requests/peak/retained", counts, "RSS", [rss([x]) for x in binaries],
              before, after, "warning", slow(before, after), flush=True)
        assert counts[1][0] < counts[0][0] and counts[1][2] <= 4356
