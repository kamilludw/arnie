"""Native record updates, including borrowed inputs and temporary lifetimes."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = """WHAT'S IN THIS CARD
    NAME: string
    COUNT: int
    TAGS: [string]
    MEMO: string?

DO IT LEARN IT WELL MAKE() CARD
    TALK TO THE HAND 1
    STAY HERE S = string.concat("A", "da")
    TAKE IT BACK CARD(NAME = S, COUNT = 0, TAGS = [S], MEMO = S)

DO IT LEARN IT WELL STEP() int
    TALK TO THE HAND 2
    TAKE IT BACK 42

DO IT LEARN IT WELL LABEL() string
    TALK TO THE HAND 3
    TAKE IT BACK string.concat("E", "ve")

LEARN IT WELL RESET(C: CARD) CARD
    TAKE IT BACK CARD(C, TAGS = [], MEMO = NO CHANCE)

IT'S SHOWTIME
    LIQUID METAL X = CARD(MAKE(),COUNT=STEP(),NAME=LABEL())
    STAY HERE OLD = X
    X = CARD(X, TAGS = list.append(X.TAGS, X.NAME), NAME = X.TAGS[0])
    TALK TO THE HAND OLD.NAME
    TALK TO THE HAND OLD.COUNT
    TALK TO THE HAND list.length(OLD.TAGS)
    TALK TO THE HAND X.TAGS[1]
    TALK TO THE HAND X.NAME
    STAY HERE M = X.MEMO
    WHAT IF THIS IS A DREAM M != NO CHANCE
        TALK TO THE HAND M
    STAY HERE MAYBE: CARD? = X
    WHAT IF THIS IS A DREAM MAYBE != NO CHANCE
        STAY HERE FRESH = RESET(CARD(MAYBE, COUNT = -9223372036854775808))
        TALK TO THE HAND FRESH.COUNT
        TALK TO THE HAND list.length(FRESH.TAGS)
        TALK TO THE HAND FRESH.MEMO == NO CHANCE
    TALK TO THE HAND CARD(CARD(X, COUNT = 0), COUNT = 9223372036854775807).COUNT
    TALK TO THE HAND NEGATIVE && CARD(MAKE(), COUNT = STEP()).COUNT == 42
"""

types = """WHAT'S IN THIS A
    N: int

WHAT'S IN THIS B
    N: int

"""
entry = """IT'S SHOWTIME
    STAY HERE X = A(N = 1)
    STAY HERE _ = """

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "main.arn"
    source.write_text(program)
    formatted = invoke("fmt", "--stdout")
    assert b"CARD(MAKE(), COUNT = STEP(), NAME = LABEL())" in formatted
    source.write_bytes(formatted)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == formatted
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout.decode().splitlines() == [
        "1", "2", "3", "Eve", "42", "1", "Eve", "Ada", "Ada", "-9223372036854775808",
        "0", "AFFIRMATIVE", "9223372036854775807", "NEGATIVE"], p
    assert b" live=0 live_bytes=0 " in p.stderr, p

    for expression, diagnostic in [
        ("A(X)", "E024"), ("A(X, )", "E024"), ("A(X, X)", "E024"),
        ("A(X, N = 1, N = 2)", "E024: duplicate field"),
        ("A(X, BAD = 0)", "E024: unknown field"),
        ("A(X, N == 0)", "E024"), ("A(X, N = 1", "E005"),
        ("A(X, N = 1.0)", "E010: field type mismatch"),
        ("A(X, N = NO CHANCE)", "E010"), ("A(X, N = UNBOUND)", "E007"),
        ("A(1, N = 0)", "E010"), ("A(B(N = 1), N = 0)", "E010"),
        ("A(NO CHANCE, N = 0)", "E010"), ("A(UNKNOWN, N = 0)", "E007"),
        ("A()", "E024: missing field"), ("A(N = 0, X)", "E024"),
    ]:
        source.write_text(types + entry + expression + "\n")
        invoke("check", error=diagnostic)

    for setup, expression, error in [
        ("    STAY HERE X: A? = NO CHANCE", "A(X, N = 1)", "E010: check against NO CHANCE"),
        ("    STAY HERE X, ERR = PAIR()", "A(X, N = 1)", "check that the error is NO CHANCE"),
        ("    STAY HERE X = A(N = 1)", "A(LOAD(), N = 1)", "E018"),
        ("    STAY HERE X = A(N = 1)", "A(X, N = LOAD().N)", "E018"),
    ]:
        source.write_text(types + """WHAT THE HELL ARE YOU ERROR
    FAILED

LEARN IT WELL PAIR() (A, ERROR?)
    TAKE IT BACK A(N = 1), NO CHANCE

DO IT LEARN IT WELL LOAD() A
    TALK TO THE HAND 0
    TAKE IT BACK A(N = 0)

LEARN IT WELL PURE() A
""" + setup + "\n    TAKE IT BACK " + expression + "\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE().N\n")
        invoke("check", error=error)

    lib = source.parent / "BOOK"
    lib.mkdir()
    (lib / "api.arn").write_text("""## A title and a copy number.
TURN IT ON WHAT'S IN THIS COPY
    TITLE: string
    NUMBER: int
""")
    source.write_text("""I HAVE DETAILED FILES BOOK

IT'S SHOWTIME
    STAY HERE X = BOOK.COPY(TITLE = "Moon", NUMBER = 1)
    TALK TO THE HAND BOOK.COPY(X, NUMBER = 2).TITLE
""")
    assert invoke("run") == b"Moon\n"

    if Path(sys.argv[1]).name == "arnie":
        for base in ("X", "A(N = X.N)", "[X][0]"):
            source.write_text(types + entry + "A(" + base + ", N = 2)\n")
            invoke("check")
            for command in ("ir", "ir-opt", "emit-ir"):
                invoke(command, error="unsupported IR body")

        # Treating X.C as X = C would silently load 99 from the local C.
        source.write_text("""WHAT'S IN THIS A
    X: int
    N: int

WHAT'S IN THIS HOLDER
    C: A

IT'S SHOWTIME
    STAY HERE C = 99
    STAY HERE X = HOLDER(C = A(X = 1, N = 0))
    STAY HERE Y = A(X.C, N = C)
    TALK TO THE HAND Y.X
""")
        assert invoke("run") == b"1\n"
        for command in ("ir", "ir-opt", "emit-ir"):
            invoke(command, error="unsupported IR body")
