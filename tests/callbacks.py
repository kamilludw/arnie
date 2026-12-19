"""Exercise native callback checking, formatting and generated code on either C build."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, error=None):
    result = subprocess.run([sys.argv[1], *args], capture_output=True, text=True)
    if error:
        assert result.returncode == 1 and error in result.stderr, (args, result)
    else:
        assert result.returncode == 0, (args, result)
    return result.stdout


source = """## Apply the callback.
TURN IT ON LEARN IT WELL APPLY(F: (int, int) => int) int
    TAKE IT BACK F(20, 22)

LEARN IT WELL FORWARD(G: (int, int) => int) int
    TAKE IT BACK APPLY(G)

LEARN IT WELL ADD(X: int, Y: int) int
    TAKE IT BACK X + Y

LEARN IT WELL GET(F: () => string) string
    TAKE IT BACK F()

LEARN IT WELL MESSAGE() string
    TAKE IT BACK string.concat("O", "K")

IT'S SHOWTIME
    TALK TO THE HAND FORWARD(ADD)
    TALK TO THE HAND GET(MESSAGE)
"""

with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text(source.replace(" => ", "=>"))
    assert run("run", file) == "42\nOK\n"
    run("fmt", file)
    assert file.read_text() == source
    run("fmt", file, "--check")
    assert run("run", file) == "42\nOK\n"
    assert "(int, int) => int" in run("describe", file)
    for old, new, code in [
        ("FORWARD(ADD)", "FORWARD(MESSAGE)", "E021"),
        ("FORWARD(ADD)", "FORWARD(42)", "E010"),
        ("F(20, 22)", "F(20)", "E021"),
        ("F(20, 22)", "F(20, 22, 1)", "E021"),
        ("F(20, 22)", "F(20, AFFIRMATIVE)", "E010"),
        ("ADD(X: int, Y: int) int\n    TAKE IT BACK X + Y", "ADD(_: bool, Y: int) int\n    TAKE IT BACK Y", "E010"),
        ("Y: int) int\n    TAKE IT BACK X + Y", "Y: int) float\n    TAKE IT BACK float.fromInt(X + Y)", "E010"),
        ("APPLY(F: (int, int)", "APPLY(F: (int, bool)", "E010"),
        ("=> int", "-> int", "E017"),
        ("GET(MESSAGE)", "GET(MISSING)", "E019"),
        ("LEARN IT WELL MESSAGE() string", "DO IT LEARN IT WELL MESSAGE() string\n    TALK TO THE HAND 1", "E018"),
        ("TAKE IT BACK F()", "TAKE IT BACK F", "E010"),
        ("F: () => string", "F: () => string?", "E017"),
    ]:
        assert old in source
        file.write_text(source.replace(old, new))
        run("check", file, error=code)
    file.write_text("""LEARN IT WELL apply(f: (int) => int) int
    TAKE IT BACK f(5)

LEARN IT WELL inc(x: int) int
    TAKE IT BACK x + 1

IT'S SHOWTIME
    TALK TO THE HAND apply(inc)
""")
    run("--strict-names", "check", file, error="E004")
    assert run("--legacy-names", "run", file) == "6\n"

    file.write_text("""DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL APPLY(F: (int, int) => int) int
    TAKE IT BACK F(TRACE(1), TRACE(2))

LEARN IT WELL SUB(X: int, Y: int) int
    TAKE IT BACK X - Y

IT'S SHOWTIME
    TALK TO THE HAND APPLY(SUB)
""")
    assert run("run", file) == '1\n2\n-1\n'

    file.write_text("""LEARN IT WELL LOOP(F: (int) => int, X: int) int
    WHAT IF THIS IS A DREAM X == 0
        TAKE IT BACK F(X)
    TAKE IT BACK LOOP(F, X - 1)

LEARN IT WELL ADD_ONE(X: int) int
    TAKE IT BACK X + 1

IT'S SHOWTIME
    TALK TO THE HAND LOOP(ADD_ONE, 100000)
""")
    assert run("run", file) == '1\n'

example = Path("examples/functions/apply.arn")
run("fmt", example, "--check")
assert run("run", example) == Path("tests/output/apply.txt").read_text()

effects = """## Apply a logging function.
TURN IT ON DO IT LEARN IT WELL APPLY(F: DO IT(int) => int, X: int) int
    TAKE IT BACK F(X)

DO IT LEARN IT WELL FORWARD(G: DO IT(int) => int) int
    TAKE IT BACK APPLY(G, 41)

DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X + 1

LEARN IT WELL INC(X: int) int
    TAKE IT BACK X + 1

IT'S SHOWTIME
    TALK TO THE HAND FORWARD(TRACE)
"""

with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text(effects.replace(" => ", "=>"))
    assert run("run", file) == "41\n42\n"
    assert "DO IT(int) => int" in run("describe", file)
    run("fmt", file)
    assert file.read_text() == effects
    run("fmt", file, "--check")
    for old, new, code in [
        ("DO IT LEARN IT WELL APPLY", "LEARN IT WELL APPLY", "E018"),
        ("DO IT LEARN IT WELL FORWARD", "LEARN IT WELL FORWARD", "E018"),
        ("FORWARD(TRACE)", "FORWARD(INC)", "E018"),
        ("G: DO IT(int)", "G: (int)", "E018"),
        ("F: DO IT(int)", "F: DO IT int", "E017"),
        ("F: DO IT(int)", "_: DO IT(int)", "E019"),
        ("F(X)", "F(AFFIRMATIVE)", "E010"),
    ]:
        assert old in effects
        file.write_text(effects.replace(old, new))
        run("check", file, error=code)
    file.write_text(effects.replace("F: DO IT", "_: DO IT").replace("F(X)", "X"))
    run("check", file, error="E023")

    composed = effects.replace("FORWARD(TRACE)", "FORWARD(TRACE => INC => TRACE)")
    file.write_text(composed.replace(" => ", "=>"))
    assert run("run", file) == "41\n43\n44\n"
    run("fmt", file)
    assert file.read_text() == composed
    run("fmt", file, "--check")
    for stages, result in [
        ("INC => TRACE", "42\n43\n"),
        ("TRACE => INC", "41\n43\n"),
    ]:
        file.write_text(effects.replace("FORWARD(TRACE)", f"FORWARD({stages})"))
        assert run("run", file) == result
    for old, new, code in [
        ("TRACE => INC => TRACE", "INC => INC", "E018"),
        ("TRACE => INC => TRACE", "TRACE => APPLY", "E021"),
        ("TRACE => INC => TRACE", "TRACE => MISSING", "E019"),
        ("TRACE => INC => TRACE", "TRACE => ", "E010"),
        ("APPLY(G, 41)", "APPLY(G => INC, 41)", "E010"),
        ("APPLY(G, 41)", "APPLY(INC => G, 41)", "E010"),
        ("INC(X: int) int\n    TAKE IT BACK X + 1", "INC(_: bool) int\n    TAKE IT BACK 0", "E010"),
    ]:
        file.write_text(composed.replace(old, new))
        run("check", file, error=code)
    pure = source.replace("FORWARD(ADD)", "FORWARD(ADD => INC)").replace(
        "IT'S SHOWTIME", "LEARN IT WELL INC(X: int) int\n    TAKE IT BACK X + 1\n\nIT'S SHOWTIME")
    file.write_text(pure)
    assert run("run", file) == "43\nOK\n"
    file.write_text(pure.replace("LEARN IT WELL INC(X: int) int",
                                "DO IT LEARN IT WELL INC(X: int) int\n    TALK TO THE HAND X"))
    run("check", file, error="E018")
    file.write_text(source.replace("GET(MESSAGE)", "GET(MESSAGE => MORE)").replace(
        "IT'S SHOWTIME", 'LEARN IT WELL MORE(X: string) string\n    TAKE IT BACK string.concat(X, "!")\n\nIT\'S SHOWTIME'))
    assert run("run", file) == "42\nOK!\n"

example = Path("examples/functions/compose.arn")
run("fmt", example, "--check")
assert run("run", example) == Path("tests/output/compose.txt").read_text()

lambdas = """DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL BOTH(F: DO IT(int, int) => int, X: int) int
    TAKE IT BACK F(TRACE(X), TRACE(X + 1))

IT'S SHOWTIME
    TALK TO THE HAND BOTH(DO IT(A: int, B: int) int => TRACE(A - B), TRACE(20))
"""

with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text(lambdas.replace(" => ", "=>").replace(": ", ":"))
    assert run("run", file) == "20\n20\n21\n-1\n-1\n"
    run("fmt", file)
    assert file.read_text() == lambdas, file.read_text()
    run("fmt", file, "--check")
    assert run("run", file) == "20\n20\n21\n-1\n-1\n"
    for old, new, code in [
        ("A: int", "A", "E017"),
        ("int => TRACE", "=> TRACE", "E017"),
        ("int => TRACE", "int TRACE", "E017"),
        ("B: int", "A: int", "E009"),
        ("A: int, ", "", "E021"),
        ("B: int", "B: bool", "E010"),
        ("int => TRACE", "bool => TRACE", "E010"),
        ("TRACE(A - B)", "TRACE(A - B) == 1", "E022"),
        ("DO IT(A", "(A", "E018"),
        ("TRACE(A - B)", "A - B", "E023"),
    ]:
        assert old in lambdas
        file.write_text(lambdas.replace(old, new))
        run("check", file, error=code)
    inline = source.replace("FORWARD(ADD)", "FORWARD((A: int, B: int) int => A + B)").replace(
        "GET(MESSAGE)", 'GET(() string => string.concat("O", "K"))')
    file.write_text(inline)
    assert run("run", file) == "42\nOK\n"
    for old, new, code in [
        ("A + B", "A", "E014"),
        ("A + B", "A + MISSING", "E007"),
        ("A + B", "A + OUTER", "E014"),
        ("A + B", "A + B + PRINT()", "E018"),
        ("A + B", "FORWARD((X: int, Y: int) int => MISSING + X + Y)", "E007"),
    ]:
        file.write_text(inline.replace(old, new).replace("IT'S SHOWTIME", """DO IT LEARN IT WELL PRINT() int
    TALK TO THE HAND 0
    TAKE IT BACK 1

IT'S SHOWTIME
    STAY HERE OUTER = 2
    TALK TO THE HAND OUTER"""))
        run("check", file, error=code)
    file.write_text(inline.replace("A + B", "A + B + APPLY((X: int, Y: int) int => X - Y)"))
    assert run("run", file) == "40\nOK\n"

example = Path("examples/functions/lambda.arn")
run("fmt", example, "--check")
assert run("run", example) == Path("tests/output/lambda.txt").read_text()

with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text("""LEARN IT WELL CALL(S: string, F: (string) => string) string
    TAKE IT BACK F(S)

IT'S SHOWTIME
    TALK TO THE HAND CALL(string.concat("A", "B"), (S: string) string => S)
    TALK TO THE HAND CALL("X", (S: string) string => string.concat(S, "Y"))
""")
    c = Path(d) / "program.c"
    c.write_text(run("emit-c", file))
    binary = Path(d) / "program"
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", c, "-o", binary], check=True)
    result = subprocess.run([binary], capture_output=True, text=True, check=True)
    assert result.stdout == "AB\nXY\n" and "ARC allocations=2 live=0 live_bytes=0 " in result.stderr, result

closure = """LEARN IT WELL MAKE(N: int) (int) => int
    STAY HERE OFFSET = N + 1
    TAKE IT BACK (X: int) int => OFFSET + X

LEARN IT WELL APPLY(F: (int) => int) int
    TAKE IT BACK F(40)

IT'S SHOWTIME
    STAY HERE F = MAKE(1)
    STAY HERE G = F
    TALK TO THE HAND APPLY(G)
    TALK TO THE HAND APPLY(MAKE(0))
    TALK TO THE HAND APPLY((X: int) int => X + APPLY((_: int) int => X))
"""
with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text(closure.replace(" => ", "=>"))
    run("fmt", file)
    assert file.read_text() == closure, file.read_text()
    run("fmt", file, "--check")
    assert run("run", file) == "42\n41\n80\n"
    for old, new, error in [
        ("STAY HERE OFFSET", "LIQUID METAL OFFSET", "E010: cannot capture a mutable local"),
        ("STAY HERE G", "LIQUID METAL G", "E010"),
        ("OFFSET + X", "OFFSET + X == 0", "E022"),
        ("OFFSET + X", "OUTSIDE + X", "E007"),
        ("OFFSET + X", "OFFSET + X + APPLY(F)", "E019"),
        ("APPLY(G)", "G == F", "E010"),
        ("APPLY(G)", "G[0]", "E010"),
        ("APPLY(G)", "map.length(G)", "E010"),
        ("(X: int) int => OFFSET", "(X: int) => OFFSET", "E017"),
    ]:
        file.write_text(closure.replace(old, new))
        run("check", file, error=error)

tail = """LEARN IT WELL MAKE(S: string) () => string
    TAKE IT BACK () string => S

LEARN IT WELL KEEP(F: () => string, N: int) () => string
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK F
    TAKE IT BACK KEEP(F, N - 1)

IT'S SHOWTIME
    STAY HERE F = KEEP(MAKE(string.concat("O", "K")), 100000)
    TALK TO THE HAND F()
"""
with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "main.arn"
    file.write_text(tail)
    c = Path(d) / "program.c"
    c.write_text(run("emit-c", file))
    binary = Path(d) / "program"
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", c, "-o", binary], check=True)
    result = subprocess.run([binary], capture_output=True, text=True, check=True)
    assert result.stdout == "OK\n" and "ARC allocations=2 live=0 live_bytes=0 " in result.stderr, result
    file.write_text(tail.replace("F: () => string", "F: () => int").replace(
        "N: int) () => string", "N: int) () => int"))
    run("check", file, error="E010")

example = Path("examples/functions/closure.arn")
run("fmt", example, "--check")
assert run("run", example) == Path("tests/output/closure.txt").read_text()
