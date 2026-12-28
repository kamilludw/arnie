"""Pair native update chains, checking results independently of the compilers."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def measure(root, name, initial, update, result, count, answer):
    source = root / "chain.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL {initial}
    LIQUID METAL I = 0
    REPEAT I < {count}
        {update}
        I += 1
    {result}
""")
    binaries = []
    for index, compiler in enumerate(sys.argv[1:]):
        binary = root / f"run{index}"
        run([compiler, "build", source, "-o", binary, "--release"], b"")
        binaries.append(binary)
    samples = [[], []]
    for i in range(10):
        for j in [i % 2, 1 - i % 2]:
            elapsed = run([binaries[j]], f"{answer}\n".encode())
            if i:
                samples[j].append(elapsed)
    before, after = map(stats, samples)
    print(name, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: nested_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    measure(root, "list", "XS: [int] = []", "XS = list.append(list.append(XS, I), -I)",
            "TALK TO THE HAND list.length(XS) + XS[200] + XS[11999]", 6000, 12000 + 100 - 5999)
    measure(root, "put", "XS = list.fill(8192, 0)",
            "XS = list.put(list.put(XS, 0, I), 8191, -I)",
            "TALK TO THE HAND XS[0] - XS[8191]", 6000, 2 * 5999)
    measure(root, "map", "M: {int: int} = {}", "M = map.put(map.put(M, I, I), I, -I)",
            """LIQUID METAL TOTAL = map.length(M)
    REPEAT VALUE in M
        TOTAL += VALUE
    TALK TO THE HAND TOTAL""", 2500, 2500 - sum(range(2500)))
    measure(root, "set", "S: {int} = {}", "S = set.add(set.add(S, I), I + 1500)",
            """LIQUID METAL TOTAL = set.length(S)
    REPEAT VALUE in S
        TOTAL += VALUE
    TALK TO THE HAND TOTAL""", 1500, 3000 + sum(range(3000)))
    measure(root, "heap", "Q = priority.new(6000)",
            "Q = priority.push(priority.push(Q, I, -I), I, I)",
            "TALK TO THE HAND priority.length(Q) + Q[2]", 3000, 6000 + 2999)
