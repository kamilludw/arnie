"""Check direct reads, nested updates and escaping values on both task paths."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


tables = """WHAT'S IN THIS ROW
    COUNTS: {string: int}
    KEYS: {string}

LEARN IT WELL READ(ROWS: [ROW], KEY: string) int
    STAY HERE N = ROWS[0].COUNTS[KEY]
    WHAT IF THIS IS A DREAM N != NO CHANCE && set.contains(ROWS[0].KEYS, KEY)
        TAKE IT BACK N + map.length(ROWS[0].COUNTS) + set.length(ROWS[0].KEYS)
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE ROWS = [ROW(COUNTS = {"a": 40}, KEYS = {"a"})]
    HE HAD TO SPLIT
        STAY HERE A = READ(ROWS, "a")
        STAY HERE B = READ(ROWS, "b")
    TALK TO THE HAND A
    TALK TO THE HAND B
"""


def emit(source):
    path.write_text(source)
    formatted = subprocess.check_output([driver, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([driver, "fmt", path, "--check"], check=True)
    code = subprocess.check_output([driver, "emit-c", path], text=True)
    assert code == subprocess.check_output([driver, "emit-c", path], text=True)
    return code


def check(code, expected):
    for mode in ("thread", "inline"):
        flags = [] if mode == "thread" else ["-DARNIE_DETERMINISTIC", "-DARNIE_ARC_STATS"]
        subprocess.run(["cc", "-std=c17", "-O1", "-pthread", *flags, "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-x", "c", "-", "-o", binary],
                       text=True, input=code, check=True)
        result = subprocess.run([binary], env=dict(os.environ, ARNIE_TASK_TRACE="1"),
                                timeout=20, capture_output=True, text=True, check=True)
        assert result.stdout == expected, result
        assert result.stderr.count(f" call {mode}\n") == 2, result
        if mode == "inline":
            assert " live=0 live_bytes=0 " in result.stderr, result


with tempfile.TemporaryDirectory() as directory:
    driver = Path(sys.argv[1]).resolve()
    path = Path(directory) / "main.arn"
    binary = path.with_suffix("")
    code = emit(tables)
    check(code, "42\n-1\n")
    body = code.split("restart: ;", 1)[1].split("\n}", 1)[0]
    assert "map_get(" in body, body
    assert "arcMap(" not in body, body

    lifetime = """WHAT'S IN THIS ROW
    NAMES: [string]

LEARN IT WELL BOX(S: string) ROW
    TAKE IT BACK ROW(NAMES = [string.concat(S, " city")])

LEARN IT WELL FIRST(R: ROW) string
    TAKE IT BACK R.NAMES[0]

LEARN IT WELL SAVE(R: ROW) () => string
    STAY HERE NAME = R.NAMES[0]
    TAKE IT BACK () string => NAME

LEARN IT WELL CHANGE(P: [ROW], S: string) bool
    STAY HERE N = list.length(list.append(P[0].NAMES, S))
    STAY HERE NEW = list.put(P[0].NAMES, 0, S)
    TAKE IT BACK N == 2 && NEW[0] == S && P[0].NAMES[0] == "Old city"

IT'S SHOWTIME
    STAY HERE F = SAVE(BOX("Long forgotten"))
    STAY HERE TEMP = BOX("Temporary").NAMES[0]
    STAY HERE RETURNED = FIRST(BOX("Returned"))
    LIQUID METAL R = BOX("Original")
    STAY HERE BEFORE = R.NAMES[0]
    R = ROW(NAMES = [])
    STAY HERE P = [BOX("Old")]
    HE HAD TO SPLIT
        STAY HERE A = CHANGE(P, "east")
        STAY HERE B = CHANGE(P, "west")
    TALK TO THE HAND A && B
    TALK TO THE HAND P[0].NAMES[0]
    TALK TO THE HAND BEFORE
    TALK TO THE HAND list.length(R.NAMES)
    TALK TO THE HAND TEMP
    TALK TO THE HAND RETURNED
    TALK TO THE HAND F()
"""
    check(emit(lifetime), "AFFIRMATIVE\nOld city\nOriginal city\n0\nTemporary city\n"
                          "Returned city\nLong forgotten city\n")

    order = """WHAT'S IN THIS ROW
    XS: [int]

DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL ID(X: int) int
    TAKE IT BACK X

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE I = ID(1)
    TALK TO THE HAND ROW(XS = [TRACE(42)]).XS[TRACE(I)]
"""
    path.write_text(order)
    bad = subprocess.run([driver, "run", path], capture_output=True, text=True)
    assert (bad.returncode, bad.stdout, bad.stderr) == (
        1, "42\n1\n", "line 14: list range out of bounds\n"), bad
    path.write_text(order.replace("TRACE(I)", "I == 1"))
    bad = subprocess.run([driver, "check", path], capture_output=True, text=True)
    assert bad.returncode == 1 and "E010: expected int" in bad.stderr, bad
