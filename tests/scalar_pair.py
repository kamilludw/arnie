"""Measure copied slices, in-place truncation and release with a managed control."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def compare(root, kind, item, read, rounds):
    source = root / "slice.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL XS: [{kind}] = []
    REPEAT list.length(XS) < 4097
        XS = list.append(XS, {item})
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < {rounds}
        STAY HERE START = I % 2
        LIQUID METAL YS = XS[START..START + 4096]
        YS = YS[0..2048]
        TOTAL += {read}
        I += 1
    TALK TO THE HAND TOTAL
""")
    expected = sum((999 + i % 2 if kind == "int" else len(str(999 + i % 2)))
                   for i in range(rounds))
    samples = {}
    for i, compiler in enumerate(sys.argv[1:]):
        exe = root / f"app{i}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        samples[exe] = []
    for trial in range(10):
        for exe in list(samples)[::1 if trial % 2 else -1]:
            elapsed = run([exe], f"{expected}\n".encode())
            if trial:
                samples[exe].append(elapsed)
    baseline, candidate = map(stats, samples.values())
    print(kind, rounds, expected, baseline, candidate, "warning", slow(baseline, candidate))


if len(sys.argv) != 3:
    sys.exit("usage: scalar_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    compare(Path(folder), "int", "list.length(XS)", "YS[999]", 10000)
    compare(Path(folder), "string", "string.fromInt(list.length(XS))",
            "string.length(YS[999])", 1000)
