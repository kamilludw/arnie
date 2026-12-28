"""Alternate validated native release builds on full and interrupted slice loops."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, early):
    size, rounds = 131072, 256
    stop = "            ABORT MISSION\n" if early else ""
    source = root / "slice.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL XS = list.fill({size}, 0)
    LIQUID METAL I = 0
    REPEAT I < {size}
        XS = list.put(XS, I, I)
        I += 1
    LIQUID METAL TOTAL = 0
    LIQUID METAL LO = 1
    REPEAT LO <= {rounds}
        REPEAT J, X in XS[LO..{size} - LO]
            TOTAL += (J + 1) * X
{stop}        LO += 1
    TALK TO THE HAND TOTAL
""")
    answer = 0
    for lo in range(1, rounds+1):
        n = 1 if early else size - 2*lo
        # Sum k * (lo + k - 1) for k from 1 to n.
        answer += n*(n+1)*(2*n+1)//6 + (lo-1)*n*(n+1)//2
    binaries = []
    for i, compiler in enumerate(sys.argv[1:]):
        exe = root / f"run{i}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        binaries.append(exe)
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            elapsed = run([binaries[i]], f"{answer}\n".encode())
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print("early" if early else "full", before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: slice_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    measure(Path(folder), False)
    measure(Path(folder), True)
