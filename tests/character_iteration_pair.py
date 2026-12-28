"""Paired full and first-item traversals. Validate checksums before measuring RSS."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


def measure(folder, kind, early):
    seed = "猫é😀\0"
    copies = 65536
    points = kind == "points"
    expr = "string.codePoints(S)" if points else 'string.split(S, "")'
    add = "C" if points else "string.length(C)"
    stop = "\n        ABORT MISSION" if early else ""
    text = seed[:1] if early else seed * copies
    total = sum(map(ord, text)) if points else len(text)
    expected = f"{total}\n".encode()
    source = folder / "scan.arn"
    source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL S = "猫é😀\\0"
    LIQUID METAL N = 1
    REPEAT N < {copies}
        S = string.concat(S, S)
        N *= 2
    LIQUID METAL TOTAL = 0
    REPEAT C in {expr}
        TOTAL += {add}{stop}
    TALK TO THE HAND TOTAL
""")
    print(kind, "first" if early else "full", len(seed.encode()) * copies, "input bytes")
    binaries = [folder / f"scan{i}" for i in range(2)]
    for compiler, exe in zip(sys.argv[1:], binaries):
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        code = subprocess.check_output([compiler, "emit-c", source])
        run([compiler, "emit-c", source], code)
        run([exe], expected)
        print(compiler, "C", len(code), "executable", exe.stat().st_size, "RSS", rss([exe]))
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1-pair % 2):
            samples[i].append(run([binaries[i]], expected))
    before, after = map(stats, samples)
    print(before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: character_iteration_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    for kind in ("points", "letters"):
        for early in (False, True):
            measure(Path(tmp), kind, early)
