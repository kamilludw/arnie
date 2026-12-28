"""Alternate two release programs and validate FIFO order independently."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, size, steps, rotate):
    source = root / "front.arn"
    append = f"        XS = list.append(XS, I + {size})\n" if rotate else ""
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL XS = list.fill({size}, 0)
    LIQUID METAL I = 0
    REPEAT I < {size}
        XS = list.put(XS, I, I)
        I += 1
    I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < {steps}
        TOTAL += XS[0] * (I + 1)
        XS = XS[1..list.length(XS)]
{append}        I += 1
    REPEAT X in XS
        TOTAL += X * (I + 1)
        I += 1
    TALK TO THE HAND TOTAL
    TALK TO THE HAND list.length(XS)
""")
    remaining = size if rotate else 0
    answer = sum(i * (i+1) for i in range(steps + remaining))
    binaries = []
    for i, compiler in enumerate(sys.argv[1:]):
        exe = root / f"run{i}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        binaries.append(exe)
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            elapsed = run([binaries[i]], f"{answer}\n{remaining}\n".encode())
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print("rotate" if rotate else "drain", before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: list_front_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    measure(Path(folder), 16384, 16384, False)
    measure(Path(folder), 4096, 16384, True)
