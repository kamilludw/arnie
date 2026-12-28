"""Pair equivalent bounded integer recurrences before and after explicit shifts."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: integer_pair.py BASELINE CANDIDATE")

# Keep each input below 2**32 so the older checked operators never overflow.
steps = ["""        STAY HERE A = X * 17 + 13 - I
        STAY HERE B = int.bitAnd(int.rotateLeft(X, -3), 536870911)
        STAY HERE C = int.rotateLeft(X, 11)""",
         """        STAY HERE A = int.wrappingSub(int.wrappingAdd(int.wrappingMul(X, 17), 13), I)
        STAY HERE B = int.shiftRight(X, 3)
        STAY HERE C = int.shiftLeft(X, 11)"""]
count = 2000000
x = 1
for i in range(count):
    x = ((x * 17 + 13 - i) ^ (x >> 3) ^ (x << 11)) % 2**32

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    samples = [[], []]
    binaries = [path.with_suffix(f".{i}") for i in range(2)]
    for compiler, step, binary in zip(sys.argv[1:], steps, binaries):
        path.write_text(f"""IT'S SHOWTIME
    LIQUID METAL I = 0
    LIQUID METAL X = 1
    REPEAT I < {count}
{step}
        X = int.bitAnd(int.bitXor(A, int.bitXor(B, C)), 4294967295)
        I += 1
    TALK TO THE HAND X
""")
        run([compiler, "build", path, "-o", binary, "--release"], b"")
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            elapsed = run([binaries[i]], f"{x}\n".encode())
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print("steps", count, "result", x, before, after, "warning", slow(before, after))
