"""Time validated whole-record assignments with alternating driver order."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, label, initial, body, result, answer):
    source = root / "fields.arn"
    source.write_text(f"""WHAT'S IN THIS BOARD
    DATA: [int]
    COUNT: int

IT'S SHOWTIME
    LIQUID METAL B = BOARD(DATA = {initial}, COUNT = 0)
    LIQUID METAL I = 0
    REPEAT I < 8192
        {body}
        I += 1
    {result}
""")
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
    print(label, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: record_field_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    measure(root, "list", "list.fill(8192, 0)",
            "B = BOARD(B, DATA = list.put(B.DATA, I, I), COUNT = B.COUNT + 1)",
            """LIQUID METAL TOTAL = B.COUNT
    REPEAT ITEM in B.DATA
        TOTAL += ITEM
    TALK TO THE HAND TOTAL""", 8192 + sum(range(8192)))
    measure(root, "heap", "priority.new(8192)",
            "B = BOARD(B, DATA = priority.push(B.DATA, I, -I), COUNT = B.COUNT + 1)",
            """LIQUID METAL TOTAL = B.COUNT
    REPEAT priority.length(B.DATA) > 0
        TOTAL += B.DATA[2] * priority.length(B.DATA)
        B = BOARD(B, DATA = priority.pop(B.DATA))
    TALK TO THE HAND TOTAL""", 8192 + sum(i * (i + 1) for i in range(8192)))
