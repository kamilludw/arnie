"""Exercise borrowed parameters, escaping elements and concurrent appenders."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from call_updates import run
from record_reads import measure


def kernel(size, passes, parallel):
    split = """    HE HAD TO SPLIT
        STAY HERE A = SUM(XS, 0, MID, 0)
        STAY HERE B = SUM(XS, MID, N, 0)
    TALK TO THE HAND A + B""" if parallel else """    TALK TO THE HAND SUM(XS, 0, N, 0)"""
    program = f"""LEARN IT WELL READ(XS: [string], I: int) int
    STAY HERE LABEL = XS[I]
    TAKE IT BACK string.length(LABEL)

LEARN IT WELL SUM(XS: [string], I: int, END: int, TOTAL: int) int
    WHAT IF THIS IS A DREAM I == END
        TAKE IT BACK TOTAL
    TAKE IT BACK SUM(XS, I + 1, END, TOTAL + READ(XS, I % list.length(XS)))

IT'S SHOWTIME
    LIQUID METAL DATA: [string] = []
    REPEAT list.length(DATA) < {size}
        DATA = list.append(DATA, "r{{list.length(DATA)}}")
    STAY HERE XS = DATA
    STAY HERE N = list.length(XS) * {passes}
"""
    if parallel:
        program += "    STAY HERE MID = N / 2\n"
    answer = sum(len(f"r{i}") for i in range(size)) * passes
    return program + split + "\n", f"{answer}\n".encode()


aliases = """LEARN IT WELL KEEP(XS: [string]) () => string
    STAY HERE S = XS[0]
    TAKE IT BACK () string => S

LEARN IT WELL PICK(XS: [string], YS: [string], N: int) string
    WHAT IF THIS IS A DREAM N == 0
        STAY HERE S = XS[0]
        TAKE IT BACK S
    WHAT IF THIS IS A DREAM N == 1
        TAKE IT BACK PICK(XS, ["other{N}"], 0)
    TAKE IT BACK PICK(YS, XS, N - 1)

LEARN IT WELL CHANGE(XS: [string], YS: [string]) [string]
    STAY HERE NEW = list.append(XS, "end")
    TAKE IT BACK list.put(NEW, 0, YS[0])

DO IT LEARN IT WELL MARK(I: int) int
    TALK TO THE HAND I
    TAKE IT BACK I

IT'S SHOWTIME
    STAY HERE F = KEEP([string.concat("a", "!")])
    LIQUID METAL XS = [string.concat("b", "!")]
    STAY HERE FIRST = XS[MARK(0)]
    STAY HERE S = PICK(XS, [string.concat("c", "!")], MARK(1000))
    TALK TO THE HAND PICK(XS, XS, 1)
    XS = CHANGE(XS, XS)
    TALK TO THE HAND XS[1]
    XS = []
    TALK TO THE HAND F()
    TALK TO THE HAND FIRST
    TALK TO THE HAND S
"""


transfer = """WHAT'S IN THIS CARD
    S: string

LEARN IT WELL MOVE(A: CARD, B: CARD, N: int) CARD
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK B
    TAKE IT BACK MOVE(CARD(S = "new"), B, N - string.length(A.S))

LEARN IT WELL KEEP(A: [string], B: [string], N: int) [string]
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK B
    TAKE IT BACK KEEP([], B, N - list.length(A))

IT'S SHOWTIME
    LIQUID METAL X = [string.concat("b", "!")]
    X = KEEP(X, X, 1)
    TALK TO THE HAND X[0]
    LIQUID METAL C = CARD(S = string.concat("a", "!"))
    C = MOVE(C, C, 2)
    TALK TO THE HAND C.S
"""


def stress(nested):
    books = 'list.fill(7, string.concat("a", "!"))'
    source = f"[ROOM(CASE = SHELF(BOOKS = {books}))]" if nested else books
    items = "ROOMS[0].CASE.BOOKS" if nested else "ROOMS"
    element = "ROOM" if nested else "string"
    return f"""WHAT'S IN THIS SHELF
    BOOKS: [string]

WHAT'S IN THIS ROOM
    CASE: SHELF

LEARN IT WELL GROW(XS: [string], I: int) int
    STAY HERE NEXT = list.append(XS, "book{{I}}")
    TAKE IT BACK string.length(NEXT[7]) + list.length(XS)

LEARN IT WELL WRITE(XS: [string], N: int) int
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < N
        TOTAL += GROW(XS, I)
        I += 1
    TAKE IT BACK TOTAL

LEARN IT WELL READ(ROOMS: [{element}], N: int) int
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < N
        STAY HERE S = {items}[I % 7]
        TOTAL += string.length(S)
        I += 1
    TAKE IT BACK TOTAL

IT'S SHOWTIME
    STAY HERE ROOMS = {source}
    HE HAD TO SPLIT
        STAY HERE A = READ(ROOMS, 10000)
        STAY HERE B = WRITE({items}, 1000)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND {items}[6]
    TALK TO THE HAND list.length({items})
"""


def threads(path, expected):
    exe = path.with_suffix("")
    for mode in ("thread", "inline"):
        flags = [] if mode == "thread" else ["-DARNIE_DETERMINISTIC"]
        run("cc", "-std=c17", "-O2", "-pthread", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", *flags, path.with_suffix(".c"), "-o", exe)
        for _ in range(3 if mode == "thread" else 1):
            p = subprocess.run([exe], capture_output=True, timeout=60,
                               env=dict(os.environ, ARNIE_TASK_TRACE="1"))
            assert p.returncode == 0 and p.stdout == expected, p
            assert p.stderr.count(f" call {mode}\n".encode()) == 2, p


def checks(compiler, path):
    measure(compiler, path, transfer, b"b!\na!\n", True)
    measure(compiler, path, aliases, b"0\n1000\nb!\nend\na!\nb!\nc!\n", True)
    expected = b"20000\n13890\na!\n7\n"
    costs = []
    for nested in (False, True):
        _, retains, _ = measure(compiler, path, stress(nested), expected, True)
        # Seven initial slots and 1,000 independent eight-slot results.
        costs.append(("growth", nested, retains - 8007))
        threads(path, expected)
    buffers = """LEARN IT WELL SIZE(XS: [bytes]) int
    STAY HERE B = XS[0]
    TAKE IT BACK bytes.length(B)

IT'S SHOWTIME
    STAY HERE XS = [bytes.encode(string.concat("a", "b"))]
    TALK TO THE HAND SIZE(XS) + SIZE(XS)
"""
    _, base, _ = measure(compiler, path, buffers.replace("SIZE(XS)", "bytes.length(XS[0])"), b"4\n", True)
    _, reads, _ = measure(compiler, path, buffers, b"4\n", True)
    sample, _ = kernel(1, 1, True)
    for before, after, error in [
        ("XS[I]", "XS[I, I]", "E005"),
        ("XS[I]", "XS[AFFIRMATIVE]", "E010"),
        ("STAY HERE LABEL", "XS = []\n    STAY HERE LABEL", "E013"),
        ("STAY HERE LABEL", "TALK TO THE HAND I\n    STAY HERE LABEL", "E018"),
        ("string.length(LABEL)", "string.length(MISSING)", "E007"),
    ]:
        path.write_text(sample.replace(before, after))
        p = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=60)
        assert p.returncode == 1 and json.loads(p.stderr)["code"] == error, p
    costs.append(("bytes", False, reads - base))
    for size in (0, 1, 31, 1024):
        for parallel in (False, True):
            program, expected = kernel(size, 3, parallel)
            _, retains, _ = measure(compiler, path, program, expected, True)
            if parallel:
                threads(path, expected)
            # Only construction should touch the list elements' counts.
            costs.append((size, parallel, retains - size))
    assert all(extra == 0 for _, _, extra in costs), costs


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        checks(Path(sys.argv[1]).resolve(), Path(folder) / "main.arn")
