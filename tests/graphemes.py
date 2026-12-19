"""Unicode 17.0.0 extended grapheme clusters, including embedded U+0000."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


# https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt
# Original SHA-256 e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec
# Trimmed trailing spaces on two comment lines for git diff --check.
fixture = Path(__file__).with_name("unicode") / "GraphemeBreakTest.txt"
assert hashlib.sha256(fixture.read_bytes()).hexdigest() == (
    "88ead7e1c192b5d9767eb4c54cb62e177ab82afd972efc247e04599fab66b719")
clusters = []
cases = 0
for row in fixture.read_text(encoding="utf-8").splitlines():
    data = row.partition("#")[0].strip()
    if data:
        cases += 1
        for group in data.split("÷")[1:-1]:
            clusters.append("".join(chr(int(x, 16)) for x in group.split("×")).encode())
        clusters.append(b"\0")  # GB4/5 force independent boundaries on both sides.
assert cases == 766
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "clusters.arn"
    path.with_name("data").write_bytes(b"".join(clusters))
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND 42
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE PARTS = string.graphemes(MARK(S))
            STAY HERE COPY = PARTS
            REPEAT PART in COPY
                TALK TO THE HAND bytes.length(bytes.encode(PART))
                TALK TO THE HAND PART
"""
    c = invoke(["emit-c"], source)
    assert "UNICODE LICENSE V3" in c
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], cwd=d, capture_output=True, check=True)
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p.stderr
    expected = b"42\n" + b"".join(b"%d\n%s\n" % (len(x), x) for x in clusters)
    assert p.stdout == expected
    for arg, code in [('1', 'E010'), ('bytes.encode("x")', 'E010'),
                      ('', 'E021'), ('"a", "b"', 'E021')]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = string.graphemes(" + arg + ")\n", code)
    spaced = """IT'S SHOWTIME
    TALK TO THE HAND list.length(string . graphemes ( "🇵🇱🇯🇵🇬" ))
"""
    assert invoke(["run"], spaced) == "3\n"
    canonical = invoke(["fmt", "--stdout"], spaced)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    assert invoke(["run"], canonical) == "3\n"
    legacy = invoke(["emit-c"], "IT'S SHOWTIME\n    TALK TO THE HAND string.length(\"é\")\n")
    assert "UNICODE LICENSE V3" not in legacy
