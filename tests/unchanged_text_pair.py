"""Time validated UTF-8 edits and unchanged results on the same two compilers."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: unchanged_text_pair.py BASELINE CANDIDATE")

count = 8192
payload = "é🦋" * 256
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for case in ("miss", "identical", "changed"):
        changed = case == "changed"
        value = f" {payload}x " if changed else payload + "!"
        old, new = ("é", "é") if case == "identical" else ("x", "!")
        items = '[R, "."]' if changed else '[R]'
        path.write_text(f'''IT'S SHOWTIME
    STAY HERE S = string.concat("{value}", "")
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < {count}
        STAY HERE R = string.replace(string.trim(S), "{old}", "{new}")
        STAY HERE DATA = bytes.encode(string.join({items}, ""))
        STAY HERE RESULT = bytes.slice(DATA, 0, bytes.length(DATA) - {int(changed)})
        WHAT IF THIS IS A DREAM RESULT == bytes.encode("{payload}!")
            TOTAL += bytes.length(RESULT)
        I += 1
    TALK TO THE HAND TOTAL
''')
        expected = f"{count * len((payload + '!').encode())}\n".encode()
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
        print(case, before, after, "warning", slow(before, after))
