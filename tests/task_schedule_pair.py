"""Pair repeated task groups and a one-off split with independently checked totals."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: task_schedule_pair.py BASELINE CANDIDATE")

definitions = """LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

LEARN IT WELL PAIR(N: int) int
    HE HAD TO SPLIT
        STAY HERE A = STEP(N)
        STAY HERE B = STEP(N + 1)
    TAKE IT BACK A + B

"""
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for name, count in (("STEP", 1), ("STEP", 1000), ("PAIR", 1000)):
        path.write_text(definitions + f"""IT'S SHOWTIME
    LIQUID METAL I = 0
    LIQUID METAL SUM = 0
    REPEAT I < {count}
        HE HAD TO SPLIT
            STAY HERE X = {name}(I)
            STAY HERE Y = {name}(I + 1)
        SUM += X + Y
        I += 1
    TALK TO THE HAND SUM
""")
        expected = sum(2*i+3 if name == "STEP" else 4*i+8 for i in range(count))
        samples = [[], []]
        for i, compiler in enumerate(sys.argv[1:]):
            run([compiler, "build", path, "-o", path.with_suffix(f".{i}"), "--release"], b"")
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([path.with_suffix(f".{i}")], f"{expected}\n".encode())
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(name, count, before, after, "warning", slow(before, after))
