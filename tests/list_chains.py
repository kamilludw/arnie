"""List specialization, evaluation order, type errors and generated C."""
from pathlib import Path
import subprocess
import sys
import tempfile


def compile_source(source, command="check", error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for expr, error in [
        ("[1].filter((X: int) int => X)[0]", "E010: callback result mismatch"),
        ("[1].map((X: bool) bool => X)[0]", "E010: callback input mismatch"),
        ("[1].map(() int => 1)[0]", "E021: too few lambda parameters"),
        ("[1].fold(0)", "E021: expected fold callback"),
        ("[1].fold(0, (A: int, X: int) bool => A == X)", "E010: callback result mismatch"),
        ("[1].fold([1], BAD)", "E010: fold requires a scalar seed"),
        ("[1].filter(UNKNOWN)[0]", "E019: unknown callback"),
        ("[1].filter((X: int) bool => X > 0", "E021: expected ')' after list callback"),
    ]:
        compile_source("IT'S SHOWTIME\n    TALK TO THE HAND " + expr + "\n", error=error)

    # Receiver, factory and seed are evaluated once each. A type-changing
    # named composition feeds a left fold over a forwarded callback.
    source = """DO IT LEARN IT WELL ITEMS() [int]
    TALK TO THE HAND 1
    TAKE IT BACK [4, 3]

DO IT LEARN IT WELL FACTORY() (int) => int
    TALK TO THE HAND 2
    TAKE IT BACK (X: int) int => X + 1

DO IT LEARN IT WELL SEED() string
    TALK TO THE HAND 3
    TAKE IT BACK "S"

LEARN IT WELL DOUBLE(X: int) int
    TAKE IT BACK X * 2

LEARN IT WELL SHOW(X: int) string
    TAKE IT BACK "{X}"

LEARN IT WELL JOIN(A: string, X: string) string
    TAKE IT BACK string.concat(A, X)

LEARN IT WELL REDUCE(XS: [string], S: string, F: (string, string) => string) string
    TAKE IT BACK XS.fold(S, F)

IT'S SHOWTIME
    TALK TO THE HAND REDUCE(ITEMS().map(FACTORY()).map(DOUBLE => SHOW), SEED(), JOIN)
"""
    assert compile_source(source, "run") == "1\n2\n3\nS108\n"
    assert "invokeCallback" not in compile_source("""IT'S SHOWTIME
    TALK TO THE HAND map.length({"a": 1}) + [2][0]
""", "emit-c")
    assert "invokeCallback" not in compile_source("""IT'S SHOWTIME
    TALK TO THE HAND list.length([1, 2])
    TALK TO THE HAND "city.map"
""", "emit-c")
    assert compile_source("""IT'S SHOWTIME
    TALK TO THE HAND [2]. map ((X: int) int => X + 1)[0]
""", "run") == "3\n"

    # Eight stages fit in a pass. Start another one for stage nine.
    identity = ".map((X: int) int => X)"
    for length, loops in [(8, 1), (9, 2), (16, 2), (17, 3)]:
        program = "IT'S SHOWTIME\n    TALK TO THE HAND [7]" + identity * length + "[0]\n"
        assert compile_source(program, "run") == "7\n"
        generated = compile_source(program, "emit-c")
        assert generated.count("for(int64_t v") == loops, (length, generated.count("for(int64_t v"))

    # An effectful seed must stay behind a pass boundary, even after an
    # identity lambda. An upstream trap prevents the seed from running.
    source = """DO IT LEARN IT WELL START() int
    TALK TO THE HAND 9
    TAKE IT BACK 1

LEARN IT WELL ADD(A: int, X: int) int
    TAKE IT BACK A + X

IT'S SHOWTIME
    TALK TO THE HAND [2].map((X: int) int => X).fold(START(), ADD)
"""
    assert compile_source(source, "run") == "9\n3\n"
    assert compile_source(source, "emit-c").count("for(int64_t v") == 2
    path.write_text(source.replace("=> X)", "=> X / (X - 2))"))
    result = subprocess.run([sys.argv[1], "run", path], capture_output=True, text=True)
    assert result.returncode == 1 and result.stdout == "" and "division by zero" in result.stderr, result
