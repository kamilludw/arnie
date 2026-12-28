"""Compare ordered deletion and overlapping unions on two release compilers."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, name, initial, insert, update, expected):
    source = root / "tables.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL T: {initial} = {{}}
    LIQUID METAL I = 0
    REPEAT I < 4096
        T = {insert}
        I += 1
    I = 0
    REPEAT I < 2048
        T = {update}
        I += 1
    LIQUID METAL N = 0
    LIQUID METAL TOTAL = 0
    REPEAT X in T
        N += 1
        TOTAL += N * X
    TALK TO THE HAND N
    TALK TO THE HAND TOTAL
""")
    answer = f"{len(expected)}\n{sum(i*x for i, x in enumerate(expected, 1))}\n".encode()
    binaries = []
    for index, compiler in enumerate(sys.argv[1:]):
        binary = root / f"run{index}"
        run([compiler, "build", source, "-o", binary, "--release"], b"")
        binaries.append(binary)
    samples = [[], []]
    for i in range(10):
        for j in [i % 2, 1 - i % 2]:
            elapsed = run([binaries[j]], answer)
            if i:
                samples[j].append(elapsed)
    before, after = map(stats, samples)
    print(name, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: table_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    measure(root, "map", "{int: int}", "map.put(T, I, -I)", "map.delete(T, 2 * I)", range(-1, -4096, -2))
    measure(root, "set", "{int}", "set.add(T, I)", "set.delete(T, 2 * I)", range(1, 4096, 2))
    measure(root, "union", "{int}", "set.add(T, I)", "set.union(T, {I, I + 4096})", range(6144))
