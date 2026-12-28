"""Compare direct loops with stored collections and check snapshot lifetimes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args, source], capture_output=True, timeout=60)
    if error:
        assert p.returncode == 1 and not p.stdout and error.encode() in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = r'''DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND "once"
    TAKE IT BACK string.concat(S, "𐀀")

LEARN IT WELL FIRST(S: string) string
    REPEAT CH in string.split(string.concat(S, "é"), "")
        TAKE IT BACK CH
    TAKE IT BACK "missing"

IT'S SHOWTIME
    LIQUID METAL S = string.concat("é", "猫😀\0")
    STAY HERE TEXT = string.concat(S, "𐀀")
    STAY HERE POINTS = string.codePoints(TEXT)
    STAY HERE LETTERS = string.split(TEXT, "")
    REPEAT I, CP in string.codePoints(MARK(S))
        TALK TO THE HAND I
        TALK TO THE HAND CP
        TALK TO THE HAND CP == POINTS[I]
    LIQUID METAL LAST = ""
    REPEAT I, CH in string.split(TEXT, "")
        TALK TO THE HAND I
        TALK TO THE HAND CH
        TALK TO THE HAND CH == LETTERS[I]
        LAST = CH
    TALK TO THE HAND LAST
    REPEAT CH in string.split(S, "")
        S = "changed"
        REPEAT CP in string.codePoints(CH)
            TALK TO THE HAND CP
            ABORT MISSION
        GO ON
    TALK TO THE HAND S
    S = string.concat("é", "😀")
    REPEAT CP in string.codePoints(S)
        S = "new"
        TALK TO THE HAND CP
    TALK TO THE HAND S
    REPEAT I, _ in string.split("é😀", "")
        TALK TO THE HAND I
    REPEAT I, _ in string.codePoints("猫😀")
        TALK TO THE HAND I
    REPEAT _, _ in string.codePoints("")
        TALK TO THE HAND "bad"
    REPEAT _ in string.split("", "")
        TALK TO THE HAND "bad"
    TALK TO THE HAND FIRST("🦋")
    REPEAT CH in string.split(MARK("é"), "")
        LAST = CH
        ABORT MISSION
    TALK TO THE HAND LAST
    STAY HERE SEP = ":"
    REPEAT CH in string.split("a::b", SEP)
        TALK TO THE HAND CH
    REPEAT CP in string.codePoints(TEXT)[1..3]
        TALK TO THE HAND CP
'''
text = "é猫😀\0𐀀"
expected = ["once"]
for sequence in (map(ord, text), text):
    for i, value in enumerate(sequence):
        expected.extend([str(i), str(value), "AFFIRMATIVE"])
expected.extend([text[-1], *map(str, map(ord, text[:-1])), "changed", "233", "128512",
                 "new", "0", "1", "0", "1", "🦋", "once", "é", "a", "", "b", "769", "29483"])

with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.arn"
    exe = source.with_suffix("")
    source.write_text(program)
    formatted = invoke("fmt", "--stdout")
    source.write_bytes(formatted)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == formatted
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    subprocess.run(["cc", "-std=c17", "-Werror=unused-variable", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
    assert p.stdout == ("\n".join(expected) + "\n").encode(), p
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p
    for expr, error in [('string.codePoints(1)', 'E010'), ('string.split("a", 2)', 'E010'),
                        ('string.split("a")', 'E021'), ('string.codePoints(S)', 'E007')]:
        source.write_text(f"IT'S SHOWTIME\n    REPEAT X in {expr}\n        TALK TO THE HAND X\n")
        assert invoke("check", error=error) == invoke("emit-c", error=error)
    source.write_text("""IT'S SHOWTIME
    REPEAT X in string.codePoints("a")
        TALK TO THE HAND X
    TALK TO THE HAND X
""")
    invoke("check", error="E007")
    source.write_text("""DO IT LEARN IT WELL MARK() string
    TALK TO THE HAND "!"
    TAKE IT BACK "a"

LEARN IT WELL BAD() string
    REPEAT X in string.split(MARK(), "")
        TAKE IT BACK X
    TAKE IT BACK ""

IT'S SHOWTIME
    TALK TO THE HAND BAD()
""")
    invoke("check", error="E018")
    source.write_text(r"""LEARN IT WELL SCORE(S: string) int
    LIQUID METAL TOTAL = 0
    REPEAT CH in string.split(S, "")
        REPEAT CP in string.codePoints(CH)
            TOTAL += CP
    TAKE IT BACK TOTAL

COME OVER AND FIND OUT "mixed"
    NO FEAR SCORE("é😀\0") == 129382
""")
    result = subprocess.run([sys.argv[1], "test", source, "--coverage"], capture_output=True,
                            timeout=30, check=True)
    assert not result.stderr
    assert json.loads(result.stdout)["coverage"]["branches"] == {"covered": 4, "total": 4}
    # Even repeatable literal sites need no permanent field array.
    source.write_text("""LEARN IT WELL PICK() string
    REPEAT X in string.split("é😀", "")
        TAKE IT BACK X
    TAKE IT BACK ""

IT'S SHOWTIME
    TALK TO THE HAND PICK()
""")
    assert invoke("run") == "é\n".encode()
    literal = invoke("emit-c")
    assert b" = text_next(" in literal
    assert b"static String fields" not in literal and b" = text_split(" not in literal
    # Stored results, the final subscript and dynamic separators still materialize.
    assert code.count(b" = code_points(") == 2, code.count(b" = code_points(")
    assert code.count(b" = text_split(") == 2, code.count(b" = text_split(")
