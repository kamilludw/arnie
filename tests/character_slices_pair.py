"""Compare a dynamic split, list slice and join with a direct character slice."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


def measure(folder, lo):
    text = "猫é😀\0" * 65536
    hi = lo + 3
    expected = (text[lo:hi] + "\n").encode()
    expressions = ['string.join(string.split(S, "")[LO..HI], "")', "string.slice(S, LO, HI)"]
    binaries = [folder / f"slice{i}" for i in range(2)]
    print(lo, hi, len(text.encode()), "input bytes")
    for compiler, expr, exe in zip(sys.argv[1:], expressions, binaries):
        source = exe.with_suffix(".arn")
        source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL S = "猫é😀\\0"
    LIQUID METAL N = 1
    REPEAT N < 65536
        S = string.concat(S, S)
        N *= 2
    STAY HERE LO = {lo}
    STAY HERE HI = {hi}
    TALK TO THE HAND {expr}
""")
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
    sys.exit("usage: character_slices_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    for offset in (2, 327677):
        measure(Path(tmp), offset)
