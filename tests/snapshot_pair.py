"""Measure repeated appends with a live prefix and a private-list control."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, shared):
    source = root / "snapshots.arn"
    alias = "            STAY HERE OLD = XS\n" if shared else ""
    check = "list.length(OLD)" if shared else "list.length(XS) - 1"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < 128
        LIQUID METAL XS: [int] = []
        REPEAT list.length(XS) < 4096
{alias}            XS = list.append(XS, list.length(XS))
            TOTAL += {check}
        TOTAL += XS[4095]
        I += 1
    TALK TO THE HAND TOTAL
""")
    answer = f"{128*(sum(range(4096))+4095)}\n".encode()
    samples = {}
    for index, compiler in enumerate(sys.argv[1:]):
        binary = root / f"run{index}"
        run([compiler, "build", source, "-o", binary, "--release"], b"")
        samples[binary] = []
    for i in range(10):
        for binary in list(samples)[::1 if i % 2 else -1]:
            elapsed = run([binary], answer)
            if i:
                samples[binary].append(elapsed)
    before, after = map(stats, samples.values())
    print("shared", shared, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: snapshot_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    for shared in [True, False]:
        measure(Path(folder), shared)
