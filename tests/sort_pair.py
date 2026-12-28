"""Check stable permutations in paired native release builds."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, shape):
    n, rounds = 32768, 24
    state = 1
    items = []
    for i in range(n):
        state = state * 48271 % 2147483647
        items.append({"reversed": n-i, "random": state % 65536}.get(shape, i))
    if shape == "duplicates":
        key = "X % 4"
        values = sorted(items, key=lambda x: x % 4)
    else:
        key = "X"
        values = sorted(items)
    item = {"reversed": f"{n} - I", "random": "STATE % 65536"}.get(shape, "I")
    initial = "    LIQUID METAL STATE = 1\n" if shape == "random" else ""
    advance = "        STATE = STATE * 48271 % 2147483647\n" if shape == "random" else ""
    source = root / "sort.arn"
    source.write_text(f"""LEARN IT WELL KEY(X: int) int
    TAKE IT BACK {key}

IT'S SHOWTIME
    LIQUID METAL XS = list.fill({n}, 0)
    LIQUID METAL I = 0
{initial}    REPEAT I < {n}
{advance}        XS = list.put(XS, I, {item})
        I += 1
    LIQUID METAL TOTAL = 0
    I = 0
    REPEAT I < {rounds}
        REPEAT J, X in XS.sortby(KEY)
            TOTAL += (J + 1) * X
        I += 1
    TALK TO THE HAND TOTAL
""")
    answer = rounds * sum(i*x for i, x in enumerate(values, 1))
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
    print(shape, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: sort_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    for name in ("sorted", "reversed", "duplicates", "random"):
        measure(Path(folder), name)
