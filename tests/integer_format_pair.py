"""Alternate release builds and compare every output line against Python."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: integer_format_pair.py BASELINE CANDIDATE")

values = (-(2**63), -10**18, -100001, -100, -1, 0, 9, 10, 99, 100, 100001, 10**18, 2**63 - 1)
count = 20000
expected = "".join(f"{n}\n" for n in values).encode() * count
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for expr in ("string.fromInt(N)", '"{N}"', "N"):
        path.write_text(f'''IT'S SHOWTIME
    STAY HERE XS = [{", ".join(map(str, values))}]
    LIQUID METAL I = 0
    REPEAT I < {count}
        REPEAT N in XS
            TALK TO THE HAND {expr}
        I += 1
''')
        binaries = [path.with_suffix(f".{i}") for i in range(2)]
        for compiler, binary in zip(sys.argv[1:], binaries):
            run([compiler, "build", path, "-o", binary, "--release"], b"")
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(expr, before, after, "warning", slow(before, after))
