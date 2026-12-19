"""Native ordering diagnostics, argument order, scalar ownership and bounds."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for call, error in [
        ("sortby((X: int) bool => X == 0)", "E010: callback result mismatch"),
        ("lowerbound(1, (X: bool) int => 1)", "E010: callback input mismatch"),
        ("lowerbound(NEGATIVE, TRACE)", "E010"),
        ("lowerbound(0)", "E021"),
        ("sortby(TRACE)", "E018"),
        ("lowerbound(0, TRACE)", "E018"),
        ("sortby(UNKNOWN)", "E019"),
        ("sortby((X: int) int => X, 2)", "E021"),
        ("sortbylowerbound(TRACE)", "E004"),
        ("lowerboundsortby(0, TRACE)", "E004"),
        ("sortby_more(TRACE)", "E004"),
        ("lowerbound2(0, TRACE)", "E004"),
        ("map((X: int) int => X).sortbyx(TRACE)", "E004"),
    ]:
        run("check", """DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    STAY HERE _ = [1].""" + call + "\n", error)

    source = """DO IT LEARN IT WELL ITEMS() [string]
    TALK TO THE HAND 1
    TAKE IT BACK [string.concat("a", "b"), "z", "c"]

DO IT LEARN IT WELL TARGET() int
    TALK TO THE HAND 3
    TAKE IT BACK 2

DO IT LEARN IT WELL FACTORY(N: int) (string) => int
    TALK TO THE HAND N
    TAKE IT BACK (X: string) int => string.length(X)

IT'S SHOWTIME
    STAY HERE XS = ITEMS().sortby(FACTORY(2))
    TALK TO THE HAND XS.lowerbound(TARGET(), FACTORY(4))
    REPEAT X in XS
        TALK TO THE HAND X
    STAY HERE OFFSET = 1
    TALK TO THE HAND XS.lowerbound(2, (X: string) int => string.length(X) + OFFSET)
    TALK TO THE HAND [9].sortby((X: int) int => X)[0]
    STAY HERE A = [9223372036854775807, -9223372036854775808].sortby((X: int) int => X)
    TALK TO THE HAND A[0]
    TALK TO THE HAND A.lowerbound(0, (X: int) int => X)
"""
    c = path.with_suffix(".c")
    c.write_text(run("emit-c", source))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", c, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout == "1\n2\n3\n4\n2\nz\nc\nab\n0\n9\n-9223372036854775808\n1\n", p
    assert " live=0 live_bytes=0 " in p.stderr, p
