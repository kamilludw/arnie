"""Compare repeated integer-table builds with a parameterized control."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(name, definition, read):
    program = root / "read.arn"
    program.write_text(f"""{definition}

LEARN IT WELL GET(K: int) int
{read}

IT'S SHOWTIME
    LIQUID METAL SUM = 0
    LIQUID METAL I = 0
    REPEAT I < 16384
        SUM += GET(I % 128)
        I += 1
    TALK TO THE HAND SUM
""")
    expected = f"{sum(i*i for i in range(128)) * 128}\n".encode()
    samples = {}
    for i, compiler in enumerate(sys.argv[1:]):
        binary = root / f"app{i}"
        run([compiler, "build", program, "-o", binary, "--release"], b"")
        samples[binary] = []
    for i in range(10):
        for binary in list(samples)[::1 if i % 2 else -1]:
            elapsed = run([binary], expected)
            if i:
                samples[binary].append(elapsed)
    before, after = map(stats, samples.values())
    print(name, before, after, "warning", slow(before, after))


table = """LEARN IT WELL SQUARES() [int]
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 128
        STAY HERE I = list.length(XS)
        XS = list.append(XS, I * I)
    TAKE IT BACK XS"""
if len(sys.argv) != 3:
    sys.exit("usage: pure_call_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    measure("list", table, "    TAKE IT BACK SQUARES()[K]")
    measure("map", """LEARN IT WELL SQUARES() {int: int}
    LIQUID METAL M: {int: int} = {}
    REPEAT map.length(M) < 128
        STAY HERE I = map.length(M)
        M = map.put(M, I, I * I)
    TAKE IT BACK M""", """    STAY HERE X = SQUARES()[K]
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TAKE IT BACK X
    TAKE IT BACK -1""")
    measure("parameter", table.replace("()", "(N: int)").replace("128", "N"),
            "    TAKE IT BACK SQUARES(128)[K]")
