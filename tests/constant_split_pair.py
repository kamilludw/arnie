"""Time the same repeated literal split, validating count, order and field bytes."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


if len(sys.argv) != 3:
    sys.exit("usage: constant_split_pair.py BASELINE CANDIDATE")
label = "north::東京:é\\0nd:" * 16
parts = label.replace(r"\0", "\0").split(":")
iterations = 8192
source = f"""LEARN IT WELL FIELDS() [string]
    TAKE IT BACK string.split("{label}", ":")

IT'S SHOWTIME
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < {iterations}
        STAY HERE ITEMS = FIELDS()
        TOTAL += string.length(ITEMS[I % list.length(ITEMS)])
        I += 1
    TALK TO THE HAND TOTAL
    TALK TO THE HAND string.join(FIELDS(), "|")
"""
total = sum(len(parts[i % len(parts)]) for i in range(iterations))
expected = f"{total}\n{'|'.join(parts)}\n".encode()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "fields.arn"
    path.write_text(source)
    binaries = [path.with_name(f"app{i}") for i in range(2)]
    for i, compiler in enumerate(sys.argv[1:]):
        run([compiler, "build", path, "-o", binaries[i], "--release"], b"")
        c = subprocess.check_output([compiler, "emit-c", path])
        run([compiler, "emit-c", path], c)
        print(compiler, "C", len(c), "executable", binaries[i].stat().st_size,
              "RSS", rss([binaries[i]]))
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1-pair % 2):
            elapsed = run([binaries[i]], expected)
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print(before, after, "warning", slow(before, after))
