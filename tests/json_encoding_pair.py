"""Alternate release binaries, checking every encoded value and counting reads separately."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: json_encoding_pair.py BASELINE CANDIDATE")


def literal(value):
    source = json.dumps(value, ensure_ascii=False).replace("{", r"\{").replace(
        "}", r"\}")
    return source.replace(r"\u0000", r"\0") if isinstance(value, list) else source


count = 20000
text = 'a\0"雪\\😀' * 16
cases = [
    ("escaped", ["s:" + text], text),
    ("object", ["{", "s:name", ":", "s:雪", ",", "s:row", ":", "[", "42", ",",
                "true", ",", "null", "]", "}"], {"name": "雪", "row": [42, True, None]}),
]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "main.arn"
    for name, tokens, value in cases:
        expected = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        source.write_text(f"""IT'S SHOWTIME
    STAY HERE TOKENS = {literal(tokens)}
    LIQUID METAL I = 0
    REPEAT I < {count}
        STAY HERE VALUE = string.jsonEncode(TOKENS)
        WHAT IF THIS IS A DREAM VALUE == NO CHANCE
            HASTA LA VISTA, BABY 1
        WHAT IF THIS IS A DREAM VALUE != {literal(expected)}
            HASTA LA VISTA, BABY 2
        I += 1
    TALK TO THE HAND I
""")
        binaries = []
        counts = []
        output = f"{count}\n".encode()
        for i, compiler in enumerate(sys.argv[1:]):
            exe = root / f"prog{i}"
            code = subprocess.check_output([compiler, "emit-c", source])
            marker = b"static const char *jsonRead(JsonReader *r) {"
            assert code.count(marker) == 1
            probe = code.replace(marker, marker + b" fputc(82,stderr);")
            subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                           input=probe, check=True)
            p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
            assert p.stdout == output and p.stderr == b"R"*len(p.stderr)
            counts.append(len(p.stderr))
            run([compiler, "build", source, "-o", exe, "--release"], b"")
            binaries.append(exe)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], output)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(name, counts, before, after, "warning", slow(before, after), flush=True)
        assert counts == [count, 0], counts
