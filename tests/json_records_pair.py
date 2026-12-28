"""Compare allocation peaks and paired release times, checking all 128 fields."""
from pathlib import Path
import sys
import tempfile

from json_records import probe, semantics, wide

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: json_records_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    calls = [semantics(c, path) for c in sys.argv[1:]]
    print("token calls", calls)
    assert calls[0] > 0 and calls[1] == 0, calls
    for strings in (False, True):
        rows = [probe(c, path, strings) for c in sys.argv[1:]]
        print("strings" if strings else "integers", "(requests, peak bytes)", rows)
        source, expected = wide(1000, strings)
        path.write_text(source)
        binaries = [path.with_name(f"app{i}") for i in range(2)]
        for compiler, exe in zip(sys.argv[1:], binaries):
            run([compiler, "build", path, "-o", exe, "--release"], b"")
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1-pair % 2):
                elapsed = run([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(before, after, "warning", slow(before, after), flush=True)
        assert all(y < x for x, y in zip(*rows)), rows
