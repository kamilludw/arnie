"""Compare native traversal of narrow and wide rows, checking every sample."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def workload(width, count=512, passes=1024):
    fields = "\n".join(f"    F{i}: string" for i in range(width))
    values = ", ".join(f'F{i} = "r{{I}}"' for i in range(width))
    source = f"""WHAT'S IN THIS ROW
{fields}

IT'S SHOWTIME
    LIQUID METAL INPUT: [ROW] = []
    LIQUID METAL I = 0
    REPEAT I < {count}
        INPUT = list.append(INPUT, ROW({values}))
        I += 1
    STAY HERE ROWS = INPUT
    LIQUID METAL TOTAL = 0
    I = 0
    REPEAT I < {passes}
        REPEAT ITEM in ROWS
            TOTAL += string.length(ITEM.F{width-1})
        I += 1
    TALK TO THE HAND TOTAL
"""
    answer = sum(len(f"r{i}") for i in range(count)) * passes
    return source, f"{answer}\n".encode()


if len(sys.argv) != 3:
    sys.exit("usage: iteration_pair.py BASELINE CANDIDATE")

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    for width in (1, 8):
        source, expected = workload(width)
        path.write_text(source)
        for profile in ("--debug", "--release"):
            binaries = []
            for i, compiler in enumerate(sys.argv[1:]):
                exe = root / f"run{i}"
                run([compiler, "build", path, "-o", exe, profile], b"")
                binaries.append(exe)
            samples = [[], []]
            for pair in range(10):
                for i in (pair % 2, 1 - pair % 2):
                    elapsed = run([binaries[i]], expected)
                    if pair:
                        samples[i].append(elapsed)
            before, after = map(stats, samples)
            print(width, profile, before, after, "warning", slow(before, after))
