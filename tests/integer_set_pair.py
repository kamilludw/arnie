"""Alternate release builds for integer hits, misses and two controls."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def compare(root, label, setup, key, hits):
    source = root / "lookup.arn"
    source.write_text(f"""IT'S SHOWTIME
{setup}
    LIQUID METAL I = 0
    LIQUID METAL HITS = 0
    REPEAT I < 524288
        WHAT IF THIS IS A DREAM set.contains(S, {key})
            HITS += 1
        I += 1
    TALK TO THE HAND HITS
""")
    samples = {}
    for index, compiler in enumerate(sys.argv[1:]):
        exe = root / f"app{index}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        samples[exe] = []
    for trial in range(10):
        for exe in list(samples)[::1 if trial % 2 else -1]:
            elapsed = run([exe], f"{hits}\n".encode())
            if trial:
                samples[exe].append(elapsed)
    before, after = map(stats, samples.values())
    print(label, hits, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: integer_set_pair.py BASELINE CANDIDATE")
integers = """    LIQUID METAL S: {int} = {}
    REPEAT set.length(S) < 4096
        S = set.add(S, set.length(S))"""
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    compare(root, "hit", integers, "I % 4096", 524288)
    compare(root, "miss", integers, "-1 - I % 4096", 0)
    compare(root, "bool", "    STAY HERE S = {NEGATIVE}", "I % 2 == 0", 262144)
    compare(root, "string", """    STAY HERE S = {"on"}
    STAY HERE KEYS = ["on", "off"]""", "KEYS[I % 2]", 262144)
