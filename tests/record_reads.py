"""Native caller lifetimes, task sharing and ARC counts for record reads."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from call_updates import run


def workload(width, n, escape):
    fields = "".join(f"    F{i}: bytes\n" for i in range(width))
    values = ", ".join(f'F{i} = bytes.concat(bytes.encode("a"), bytes.encode("b"))'
                       for i in range(width))
    result = "bytes" if escape else "int"
    field = f"P.F{width-1}"
    read = field if escape else f"bytes.length({field})"
    call = "bytes.length(READ(P))" if escape else "READ(P)"
    return f"""WHAT'S IN THIS PACKET
{fields}
LEARN IT WELL READ(P: PACKET) {result}
    TAKE IT BACK {read}

IT'S SHOWTIME
    STAY HERE P = PACKET({values})
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < {n}
        TOTAL += {call}
        I += 1
    TALK TO THE HAND TOTAL
""", f"{2*n}\n".encode()


def measure(compiler, path, program, expected, sanitize=False):
    path.write_text(program)
    path.write_bytes(run(compiler, "fmt", path, "--stdout"))
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    assert code and code == run(compiler, "emit-c", path)
    unit, exe = path.with_suffix(".c"), path.with_suffix("")
    unit.write_bytes(code)
    flags = ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"] if sanitize else []
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", *flags, unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=60)
    assert p.returncode == 0 and p.stdout == expected, p
    match = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n", p.stderr)
    assert match, p
    allocations, retains, releases = map(int, match.groups())
    assert releases == retains + allocations, p
    return code, retains, releases


def diagnostics(compiler, path):
    program = """WHAT'S IN THIS TEXT
    VALUE: string

WHAT THE HELL ARE YOU PROBLEM
    MISSING(string)

LEARN IT WELL PICK(T: TEXT, OK: bool) (string, PROBLEM?)
    WHAT IF THIS IS A DREAM OK
        TAKE IT BACK T.VALUE, NO CHANCE
    TAKE IT BACK "", PROBLEM.MISSING(T.VALUE)

IT'S SHOWTIME
    STAY HERE DATA, ERR = PICK(TEXT(VALUE = string.concat("f", "oo")), AFFIRMATIVE)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND DATA
"""
    measure(compiler, path, program, b"foo\n", True)
    for before, after, code, line, column in [
        ("T: TEXT", "T TEXT", "E017", 7, 22),
        ('PICK(TEXT(VALUE = string.concat("f", "oo"))', "PICK(1", "E010", 13, 32),
        ("T.VALUE, NO CHANCE", "OUTSIDE.VALUE, NO CHANCE", "E007", 9, 22),
        ("    WHAT IF THIS IS A DREAM ERR == NO CHANCE\n    ", "", "E010", 14, 22),
        ("    WHAT IF THIS IS A DREAM OK", "    TALK TO THE HAND T.VALUE\n    WHAT IF THIS IS A DREAM OK",
         "E018", 8, 5),
    ]:
        path.write_text(program.replace(before, after))
        p = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=60)
        assert p.returncode == 1, p
        error = json.loads(p.stderr)
        assert (error["code"], error["line"], error["column"]) == (code, line, column), error


def checks(compiler, path):
    diagnostics(compiler, path)
    # Dispatch borrows the interface wrapper. Both concrete methods must
    # still retain the receiver's fields in addition to the local binding.
    _, retains, releases = measure(compiler, path, """TRUST ME VIEW
    LEARN IT WELL SIZE() int

WHAT'S IN THIS BOX
    LABEL: string
    XS: [int]

YOU ARE JOHN CONNOR VIEW for BOX
    LEARN IT WELL SIZE() int
        STAY HERE NEXT = list.append(self.XS, 12)
        TAKE IT BACK list.length(NEXT) + list.length(self.XS) + string.length(self.LABEL)

LEARN IT WELL READ(V: VIEW) int
    TAKE IT BACK V.SIZE()

IT'S SHOWTIME
    STAY HERE B = BOX(LABEL = string.concat("a", "b"), XS = [2])
    HE HAD TO SPLIT
        STAY HERE A = READ(B)
        STAY HERE C = READ(B)
    TALK TO THE HAND A + C
    TALK TO THE HAND list.length(B.XS)
""", b"10\n1\n", True)
    assert (retains, releases) == (3, 4), (retains, releases)

    # One source owner moves to A while B borrows the very same value.
    measure(compiler, path, """WHAT'S IN THIS BUFFER
    DATA: bytes

LEARN IT WELL ROTATE(A: BUFFER, B: BUFFER, N: int) BUFFER
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK B
    WHAT IF THIS IS A DREAM N == 1
        TAKE IT BACK ROTATE(B, BUFFER(DATA = bytes.concat(A.DATA, bytes.encode("c"))), 0)
    TAKE IT BACK ROTATE(B, A, N - 1)

IT'S SHOWTIME
    LIQUID METAL A = BUFFER(DATA = bytes.concat(bytes.encode("a"), bytes.encode("b")))
    A = ROTATE(A, A, 0)
    TALK TO THE HAND A.DATA == bytes.encode("ab")
    A = ROTATE(A, A, 100)
    TALK TO THE HAND A.DATA == bytes.encode("abc")
""", b"AFFIRMATIVE\nAFFIRMATIVE\n", True)

    measure(compiler, path, """WHAT'S IN THIS TEXT
    VALUE: string

WHAT'S IN THIS WRAPPER
    ITEM: TEXT

DO IT LEARN IT WELL NEW(S: string) TEXT
    TALK TO THE HAND S
    TAKE IT BACK TEXT(VALUE = string.concat(S, "!"))

LEARN IT WELL SWAP(A: TEXT, B: TEXT, N: int) string
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK A.VALUE
    WHAT IF THIS IS A DREAM N == 1
        TAKE IT BACK SWAP(TEXT(VALUE = string.concat(B.VALUE, "?")), A, 0)
    TAKE IT BACK SWAP(B, A, N - 1)

LEARN IT WELL UNWRAP(W: WRAPPER?) TEXT?
    WHAT IF THIS IS A DREAM W != NO CHANCE
        TAKE IT BACK W.ITEM
    TAKE IT BACK NO CHANCE

IT'S SHOWTIME
    STAY HERE FIRST = SWAP(NEW("a"), NEW("b"), 10001)
    TALK TO THE HAND FIRST
    LIQUID METAL X = NEW("c")
    STAY HERE COPY = SWAP(X, X, 0)
    X = NEW("d")
    TALK TO THE HAND COPY
    TALK TO THE HAND X.VALUE
    STAY HERE T = UNWRAP(WRAPPER(ITEM = NEW("e")))
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND T.VALUE
    TALK TO THE HAND UNWRAP(NO CHANCE) == NO CHANCE
""", b"a\nb\nb!?\nc\nd\nc!\nd!\ne\ne!\nAFFIRMATIVE\n", True)

    measure(compiler, path, """WHAT'S IN THIS LABEL
    S: string

DO IT LEARN IT WELL STOP(A: LABEL) int
    TALK TO THE HAND A.S
    HASTA LA VISTA, BABY 0

IT'S SHOWTIME
    TALK TO THE HAND STOP(LABEL(S = string.concat("st", "op")))
""", b"stop\n", True)

    # ARC instrumentation runs tasks inline. Also exercise the actual threads.
    measure(compiler, path, """WHAT'S IN THIS BAG
    XS: [int]
    INDEX: {string: int}

WHAT'S IN THIS MESSAGE
    DATA: bytes

WHAT'S IN THIS BOX
    BAGGAGE: BAG

LEARN IT WELL EXTEND(B: BOX, N: int) int
    STAY HERE XS = list.append(B.BAGGAGE.XS, N)
    STAY HERE INDEX = map.put(B.BAGGAGE.INDEX, "new", N)
    TAKE IT BACK XS[1] + map.length(INDEX) + list.length(B.BAGGAGE.XS) + map.length(B.BAGGAGE.INDEX)

LEARN IT WELL CHECK(M: MESSAGE) int
    LIQUID METAL DATA = M.DATA
    STAY HERE RESULT = bytes.writeBE(DATA, 0, 1, 42)
    WHAT IF THIS IS A DREAM RESULT != NO CHANCE
        DATA = RESULT
    TAKE IT BACK bytes.at(M.DATA, 0) + bytes.at(DATA, 0)

IT'S SHOWTIME
    STAY HERE BOXES = [BOX(BAGGAGE = BAG(XS = [1], INDEX = {"old": 1}))]
    STAY HERE M = MESSAGE(DATA = bytes.concat(bytes.encode("a"), bytes.encode("b")))
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(BOXES[0], 3)
        STAY HERE B = EXTEND(BOXES[0], 4)
        STAY HERE C = CHECK(M)
        STAY HERE D = CHECK(M)
    TALK TO THE HAND A + B + C + D
    TALK TO THE HAND bytes.at(M.DATA, 0)
    TALK TO THE HAND list.length(BOXES[0].BAGGAGE.XS)
    TALK TO THE HAND map.length(BOXES[0].BAGGAGE.INDEX)
""", b"293\n97\n1\n1\n", True)
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-O2", path.with_suffix(".c"), "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=60, env=dict(os.environ, ARNIE_TASK_TRACE="1"))
    assert p.returncode == 0 and p.stdout == b"293\n97\n1\n1\n", p
    assert p.stderr.count(b" call thread\n") == 4, p

    _, retains, releases = measure(compiler, path, """WHAT'S IN THIS MESSAGE
    B: bytes

WHAT'S IN THIS PACKET
    M: MESSAGE

LEARN IT WELL LENGTH(P: PACKET?) int
    WHAT IF THIS IS A DREAM P == NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK bytes.length(P.M.B)

IT'S SHOWTIME
    TALK TO THE HAND LENGTH(PACKET(M = MESSAGE(B = bytes.concat(bytes.encode("a"), bytes.encode("b")))))
    TALK TO THE HAND LENGTH(NO CHANCE)
""", b"2\n-1\n", True)
    assert (retains, releases) == (0, 1), (retains, releases)

    for escape in (False, True):
        for width in (1, 32):
            _, retains, releases = measure(compiler, path, *workload(width, 256, escape), True)
            assert retains == width + 256*escape and releases == retains + width, (retains, releases)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        checks(Path(sys.argv[1]).resolve(), Path(root) / "main.arn")
