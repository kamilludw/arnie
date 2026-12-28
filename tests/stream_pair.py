"""Pair a hot pure call with a single live reader in both build profiles."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: stream_pair.py BASELINE CANDIDATE")

steps = 3_000_000
answer = pow(48271, steps, 2147483647)
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    source = root / "main.arn"
    source.write_text(f"""LEARN IT WELL STEP(X: int) int
    TAKE IT BACK X * 48271 % 2147483647

IT'S SHOWTIME
    STAY HERE H, OPEN = ioReader("VERSION")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        LIQUID METAL X = 1
        LIQUID METAL I = 0
        REPEAT I < {steps}
            X = STEP(X)
            I += 1
        WHAT IF THIS IS A DREAM ioClose(H) == NO CHANCE
            TALK TO THE HAND X
""")
    for profile in ("--debug", "--release"):
        binaries = []
        for i, compiler in enumerate(sys.argv[1:]):
            exe = root / f"run{i}"
            run([compiler, "build", source, "-o", exe, profile], b"")
            binaries.append(exe)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], f"{answer}\n".encode())
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(profile, before, after, "warning", slow(before, after))
