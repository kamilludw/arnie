"""Alternate two release builds, verifying every split and the final count."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: short_strings_pair.py BASELINE CANDIDATE")

count = 4096
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for name, unit, separator, wanted in [
        ("ASCII", "A", "", "A"),
        ("empty", ",", ",", ""),
        ("UTF-8", "🦋", "", "🦋"),
    ]:
        payload = unit * 256
        fields = len(payload) + int(bool(separator))
        path.write_text(f'''IT'S SHOWTIME
    STAY HERE S = string.concat("{payload}", "")
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < {count}
        STAY HERE XS = string.split(S, "{separator}")
        WHAT IF THIS IS A DREAM list.length(XS) == {fields}
            REPEAT X in XS
                WHAT IF THIS IS A DREAM X == "{wanted}"
                    TOTAL += 1
        I += 1
    TALK TO THE HAND TOTAL
''')
        binaries = [path.with_suffix(f".{i}") for i in range(2)]
        for compiler, binary in zip(sys.argv[1:], binaries):
            run([compiler, "build", path, "-o", binary, "--release"], b"")
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], f"{count * fields}\n".encode())
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(name, before, after, "warning", slow(before, after))
