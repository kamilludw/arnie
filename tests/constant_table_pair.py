"""Compare validated hit/miss counts with alternating release executables."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(label, body):
    program = root / "read.arn"
    program.write_text(f"""LEARN IT WELL COUNT(K: string) int
{body}
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE KEYS = ["a", "z"]
    LIQUID METAL SUM = 0
    LIQUID METAL I = 0
    REPEAT I < 262144
        SUM += COUNT(KEYS[I % 2])
        I += 1
    TALK TO THE HAND SUM
""")
    samples = {}
    for i, compiler in enumerate(sys.argv[1:]):
        binary = root / f"app{i}"
        run([compiler, "build", program, "-o", binary, "--release"], b"")
        samples[binary] = []
    for i in range(10):
        for binary in list(samples)[::1 if i % 2 else -1]:
            elapsed = run([binary], b"131072\n")
            if i:
                samples[binary].append(elapsed)
    before, after = map(stats, samples.values())
    print(label, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: constant_table_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    measure("membership", """    WHAT IF THIS IS A DREAM set.contains({"a", "b", "c", "d"}, K)
        TAKE IT BACK 1""")
    measure("lookup", """    STAY HERE N = {"a": 1, "b": 2, "c": 3, "d": 4}[K]
    WHAT IF THIS IS A DREAM N != NO CHANCE
        TAKE IT BACK N""")
    measure("dynamic", """    WHAT IF THIS IS A DREAM set.contains({K, "b", "c", "d"}, "a")
        TAKE IT BACK 1""")
