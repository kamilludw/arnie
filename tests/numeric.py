"""Native numeric reference vectors, diagnostics, and evaluation order."""
import math
from pathlib import Path
import subprocess
import sys
import tempfile


def compile_source(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    for expr, code in [
        ("float.floor(1)", "E010"), ("float.fromIntExact(2.0)", "E010"),
        ("int.fromFloatExact(2)", "E010"), ("float.sqrt()", "E021"),
        ("float.hypot(1.0)", "E021"), ("float.hypot(1.0, 2)", "E010"),
        ("float.log(1.0, 2.0)", "E021"), ("float.rounded(2.0)", "E004"),
        ("float.sqrt(4.0) + 1.0", "E010"),
    ]:
        compile_source("check", "IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n", code)

    source = """DO IT LEARN IT WELL MARK(X: float) float
    TALK TO THE HAND X
    TAKE IT BACK X

LEARN IT WELL ROOT(X: float) float?
    TAKE IT BACK float.sqrt(X)

IT'S SHOWTIME
    STAY HERE H = float.hypot(MARK(3.0), MARK(4.0))
    WHAT IF THIS IS A DREAM H != NO CHANCE
        TALK TO THE HAND H
"""
    expected = ["3", "4", "5"]
    for expr, result in [
        ("float.abs(-0.0)", "0"), ("float.floor(-1.1)", "-2"),
        ("float.ceil(-0.1)", "-0"), ("float.trunc(-0.9)", "-0"),
        ("float.round(2.5)", "3"), ("float.round(-0.5)", "-1"),
        ("float.floor(-0.0)", "-0"), ("float.round(0.0 / 0.0)", "nan"),
        ("float.ceil(-1.0 / 0.0)", "-inf"),
    ]:
        source += f"    TALK TO THE HAND {expr}\n"
        expected.append(result)

    for i, (expr, result) in enumerate([
        ("float.fromIntExact(9007199254740992)", "9007199254740992"),
        ("float.fromIntExact(9007199254740994)", "9007199254740994"),
        ("float.fromIntExact(-9223372036854775808)", "-9.2233720368547758e+18"),
        ("float.fromIntExact(9223372036854775807)", None),
        ("int.fromFloatExact(9223372036854774784.0)", "9223372036854774784"),
        ("int.fromFloatExact(-9223372036854777856.0)", None),
        ("int.fromFloatExact(-0.0)", "0"), ("int.fromFloatExact(0.5)", None),
        ("int.fromFloatExact(0.0 / 0.0)", None), ("int.fromFloatExact(1.0 / 0.0)", None),
        ("ROOT(2.0)", 1.4142135623730951), ("ROOT(1.0 / 0.0)", None),
        ("float.log(2.0)", 0.6931471805599453), ("float.log(-0.0)", None),
        ("float.exp(1.0)", 2.718281828459045), ("float.exp(1000.0)", None),
        ("float.exp(-1000.0)", "0"), ("float.sin(-0.0)", "-0"),
        ("float.sin(1.0)", 0.8414709848078965), ("float.cos(1.0)", 0.5403023058681398),
        ("float.cos(1.0 / 0.0)", None), ("float.hypot(0.0 / 0.0, 1.0)", None),
        ("float.hypot(-0.0, -0.0)", "0"),
    ]):
        source += f"""    STAY HERE N{i} = {expr}
    WHAT IF THIS IS A DREAM N{i} != NO CHANCE
        TALK TO THE HAND N{i}
    I GUESS NOT
        TALK TO THE HAND "absent"
"""
        expected.append("absent" if result is None else result)

    path.write_text(source)
    formatted = subprocess.check_output([sys.argv[1], "fmt", path, "--stdout"], text=True)
    c = compile_source("emit-c", formatted)
    assert formatted == subprocess.check_output([sys.argv[1], "fmt", path, "--stdout"], text=True)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined,float-cast-overflow",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=c, text=True, check=True)
    p = subprocess.run([exe], text=True, check=True, capture_output=True)
    rows = p.stdout.splitlines()
    assert not p.stderr and len(rows) == len(expected), p
    for got, want in zip(rows, expected):
        if isinstance(want, float):
            assert math.isclose(float(got), want, rel_tol=2e-15, abs_tol=0), (got, want)
        else:
            assert got == want, (got, want)

    # Legacy calls, annotations and plain words need no checked math runtime.
    legacy = """IT'S SHOWTIME
    STAY HERE VALUE: float = float.fromInt(5)
    TALK TO THE HAND "float"
    TALK TO THE HAND float.round(VALUE)
"""
    assert "checked_sqrt" not in compile_source("emit-c", legacy)
    for call in ("float . sqrt ( 4.0 )", "int . fromFloatExact ( 3.0 )",
                 "float . fromIntExact ( 4 )"):
        assert compile_source("run", f"IT'S SHOWTIME\n    TALK TO THE HAND {call} != NO CHANCE\n") == "AFFIRMATIVE\n"
