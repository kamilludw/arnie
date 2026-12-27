"""Alternate two release builds and require identical table checksums."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def compare(root, kind, width, size=4096, rounds=64):
    # Build the keys once. Their leading decimal digit selects the mixed hash.
    key = '"{list.length(KEYS)}' + 'x'*width + '"'
    table, put, value = {
        "map": ("{string: int}", "map.put(M, K, I)", "V"),
        "set": ("{string}", "set.add(M, K)", "string.length(V)"),
        "int": ("{int: int}", "map.put(M, I, I)", "V"),
    }[kind]
    expected = sum(len(str(i))+width for i in range(size)) if kind == "set" else sum(range(size))
    source = root / "insert.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL KEYS: [string] = []
    REPEAT list.length(KEYS) < {size}
        KEYS = list.append(KEYS, {key})
    LIQUID METAL SUM = 0
    LIQUID METAL ROUND = 0
    REPEAT ROUND < {rounds}
        LIQUID METAL M: {table} = {{}}
        REPEAT I, K in KEYS
            M = {put}
        REPEAT V in M
            SUM += {value}
        ROUND += 1
    TALK TO THE HAND SUM
""".replace("I, K in", "_, K in" if kind == "set" else "I, _ in" if kind == "int" else "I, K in"))
    samples = {}
    for index, compiler in enumerate(sys.argv[1:]):
        exe = root / f"app{index}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        samples[exe] = []
    for trial in range(10):
        for exe in list(samples)[::1 if trial % 2 else -1]:
            elapsed = run([exe], f"{rounds*expected}\n".encode())
            if trial:
                samples[exe].append(elapsed)
    before, after = map(stats, samples.values())
    print(kind, width, rounds*expected, before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: map_insert_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    for workload in [("int", 0), ("map", 0), ("map", 128), ("set", 128)]:
        compare(Path(folder), *workload)
