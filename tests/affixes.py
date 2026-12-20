"""Compare native prefix and suffix calls with byte-oriented reference results."""
import subprocess
import sys
import tempfile
from pathlib import Path


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d, "test.arn")
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

LEARN IT WELL START(S: string, Q: string) bool
    TAKE IT BACK string.hasPrefix(S, Q)

IT'S SHOWTIME
    TALK TO THE HAND string.hasPrefix(MARK("abc"), MARK("a"))
    TALK TO THE HAND START("abc", "a")
    TALK TO THE HAND bytes . hasSuffix (bytes.encode(MARK("xyz")), bytes.encode(MARK("z")))
    STAY HERE Z = bytes.fromInt(0)
    STAY HERE FF = bytes.fromInt(255)
    STAY HERE RAW = bytes.concat(Z, FF)
    TALK TO THE HAND bytes.hasPrefix(RAW, Z)
    TALK TO THE HAND bytes.hasSuffix(RAW, FF)
    TALK TO THE HAND bytes.hasPrefix(RAW, bytes.concat(Z, Z))
    STAY HERE TEXT = string.decode(bytes.concat(Z, bytes.encode("a")))
    WHAT IF THIS IS A DREAM TEXT != NO CHANCE
        TALK TO THE HAND string.hasPrefix(TEXT, TEXT)
        TALK TO THE HAND string.hasSuffix(TEXT, "a")
        TALK TO THE HAND string.hasPrefix(TEXT, "a")
"""
    expected = ["abc", "a", "AFFIRMATIVE", "AFFIRMATIVE", "xyz", "z", "AFFIRMATIVE",
                "AFFIRMATIVE", "AFFIRMATIVE", "NEGATIVE", "AFFIRMATIVE", "AFFIRMATIVE", "NEGATIVE"]
    for scope in ("string", "bytes"):
        for op, predicate in [("hasPrefix", bytes.startswith), ("hasSuffix", bytes.endswith)]:
            name = f"{scope}.{op}"
            for value, needle in [("", ""), ("a", ""), ("", "a"), ("a", "aa"),
                                  ("abaaba", "aba"), ("abaaba", "baab"), ("ab", "A"),
                                  ("é", "é"), ("é", "e"), ("é", "́"), ("🐚", "🐚")]:
                args = [f'"{x}"' for x in (value, needle)]
                if scope == "bytes":
                    args = [f"bytes.encode({x})" for x in args]
                source += f"    TALK TO THE HAND {name}({', '.join(args)})\n"
                expected.append("AFFIRMATIVE" if predicate(value.encode(), needle.encode()) else "NEGATIVE")
            good, bad = ('""', 'Z') if scope == "string" else ('Z', '""')
            for args, error in [(f"({good})", "E021"), (f"({good}, {good}, 1)", "E021"),
                                (f"({good}, {bad})", "E010"), (f"({bad}, {good})", "E010"),
                                ("", "E004")]:
                invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE Z = bytes.encode("")
    TALK TO THE HAND {name}{args}
""", error)
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == expected, p
    # Two octets and three concatenations. Encoding/decoding share storage.
    assert p.stderr.startswith("ARC allocations=5 live=0 live_bytes=0 "), p.stderr
