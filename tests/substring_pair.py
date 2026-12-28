"""Alternate release binaries and verify each first offset or miss."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: substring_pair.py BASELINE CANDIDATE")


def measure(kind, width, hit):
    tail = "b" if hit else "a"
    source = "a" * 65536 + tail
    needle = "a" * (width - 1) + "b"
    count = 16 if width > 16 else 128
    if kind == "bytes":
        args = "bytes.encode(S), bytes.encode(Q)"
        offset = source.encode().find(needle.encode())
    else:
        args = "S, Q"
        offset = source.find(needle)
    expected = f"{offset}\n".encode() * count
    path.write_text(f'''IT'S SHOWTIME
    LIQUID METAL PAD = "{"a" * 256}"
    REPEAT string.length(PAD) < 65536
        PAD = string.concat(PAD, PAD)
    STAY HERE S = string.concat(PAD, "{tail}")
    STAY HERE Q = "{needle}"
    LIQUID METAL I = 0
    REPEAT I < {count}
        STAY HERE P = {kind}.search({args})
        WHAT IF THIS IS A DREAM P != NO CHANCE
            TALK TO THE HAND P
        I GUESS NOT
            TALK TO THE HAND -1
        I += 1
''')
    binaries = [path.with_suffix(f".{i}") for i in range(2)]
    for compiler, binary in zip(sys.argv[1:], binaries):
        run([compiler, "build", path, "-o", binary, "--release"], b"")
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1 - pair % 2):
            elapsed = run([binaries[i]], expected)
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print(kind, width, "late" if hit else "miss", before, after, "warning", slow(before, after))


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for kind in ("string", "bytes"):
        for width in (1, 8, 1024):
            for hit in (False, True):
                measure(kind, width, hit)
