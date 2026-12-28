"""Exercise signed results, count checks and source locations on native drivers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == status, (args, p.returncode, p.stdout[:160], p.stderr[:300])
    assert status or not p.stderr, p.stderr[:300]
    return p


def signed(x):
    return (x + 2**63) % 2**64 - 2**63


low, high = -(2**63), 2**63 - 1
values = (low, low + 1, -17, -1, 0, 1, 3, high - 1, high)
wraps = ("wrappingAdd", "wrappingSub", "wrappingMul")
shifts = ("shiftLeft", "shiftRight")
message = "shift count must be in 0..63"
compiler = Path(sys.argv[1]).resolve()
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "
trace = """DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

"""
program = trace + """DO IT LEARN IT WELL SHOW(X: int, Y: int, K: int) void
    TALK TO THE HAND int.wrappingAdd(X, Y)
    TALK TO THE HAND int.wrappingSub(X, Y)
    TALK TO THE HAND int.wrappingMul(X, Y)
    TALK TO THE HAND int.shiftLeft(X, K)
    TALK TO THE HAND int.shiftRight(X, K)
    TAKE IT BACK

IT'S SHOWTIME
"""
expected = []
for name, result in zip(wraps + shifts, (9, 5, 14, 28, 1)):
    program += f"    TALK TO THE HAND int.{name}(TRACE(7),TRACE(2))\n"
    expected.extend((7, 2, result))
for x in values:
    for k in range(64):
        y = values[k % len(values)]
        program += f"    SHOW({x}, {y}, {k})\n"
        expected.extend((signed(x+y), signed(x-y), signed(x*y),
                         signed(x * 2**k), signed((x % 2**64) // 2**k)))


def sanitized():
    code = run(compiler, "emit-c", path).stdout
    assert code == run(compiler, "emit-c", path, "--jobs", "2").stdout
    run("cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", "-x", "c", "-", "-o", binary, input=code)


def reject(expr, code, token=None):
    path.write_text(entry + expr + "\n")
    result = run(compiler, "check", path, "--json", status=1)
    assert not result.stdout
    d = json.loads(result.stderr)
    assert d["version"] == 2 and d["code"] == code, (expr, d)
    if token:
        assert path.read_bytes()[d["start"]:d["end"]] == token.encode(), d
    return d


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    binary = path.with_suffix("")
    path.write_text(program)
    formatted = run(compiler, "fmt", path, "--stdout").stdout
    path.write_bytes(formatted)
    run(compiler, "fmt", path, "--check")
    assert run(compiler, "fmt", path, "--stdout").stdout == formatted
    sanitized()
    assert run(binary).stdout == "".join(f"{v}\n" for v in expected).encode()

    for name in wraps + shifts:
        callee = "int." + name
        reject(callee + "(1)", "E021", callee)
        reject(callee + "(1, 2, 3)", "E021", callee)
        reject(callee + "(AFFIRMATIVE, 1)", "E010", "AFFIRMATIVE")
        reject(callee + "(1, 0.5)", "E010", "0.5")
        reject(callee + '(1, int.parse("3"))', "E010")
        reject(callee + "(1, UNKNOWN)", "E007")
        reject(callee + "(1, 1 / 0)", "E012")
    reject("int.shiftleft(1, 2)", "E019", "int.shiftleft")
    for expr in (f"{high} + 1", f"{low} - 1", f"{low} * -1"):
        reject(expr, "E011")

    for name, count in zip(shifts, (-1, 64)):
        for k in (low, "-1", "32 + 32", high):
            d = reject(f"int.{name}(1, {k})", "E011", str(k))
            assert d["message"] == message, d
        path.write_text(trace + entry + f"int.{name}(TRACE(-1), TRACE({count}))\n")
        sanitized()
        p = run(binary, status=1)
        assert p.stdout == f"-1\n{count}\n".encode(), p
        assert p.stderr == f"line 6: {message}\n".encode(), p

    path.write_text("""WHAT THE HELL ARE YOU FAULT
    EMPTY

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE VALUE, ERR = READ()
    TALK TO THE HAND int.wrappingAdd(VALUE, 1)
""")
    p = run(compiler, "check", path, status=1)
    assert b"E010: check that the error is NO CHANCE before reading a result" in p.stderr, p

    # These calls belong to the native subset only.
    if compiler.name == "arnie":
        path.write_text(entry + "int.shiftLeft(1, 63)\n")
        for mode in ("ir", "ir-opt", "emit-ir"):
            p = run(compiler, mode, path, status=1)
            assert b"unsupported IR body" in p.stderr, p

    # The private test protocol must preserve the checked call site in a module.
    library = path.parent / "BITS"
    library.mkdir()
    expr = "int.shiftRight(-1, K)"
    source = f"""## Extract high bits.
TURN IT ON LEARN IT WELL HIGH(K: int) int
    TAKE IT BACK {expr}
"""
    (library / "high.arn").write_text(source)
    path.write_text("""I HAVE DETAILED FILES BITS

COME OVER AND FIND OUT "bad"
    NO FEAR BITS.HIGH(64) == 1

COME OVER AND FIND OUT "good"
    NO FEAR BITS.HIGH(63) == 1

IT'S SHOWTIME
    TALK TO THE HAND BITS.HIGH(-1)
""")
    p = run(compiler, "run", path, status=1)
    assert not p.stdout and p.stderr == f"./BITS/high.arn:3:18: {message}\n".encode(), p
    p = run(compiler, "test", path, "--json", status=1)
    assert not p.stderr
    bad, good = json.loads(p.stdout)["tests"]
    start = source.index(expr)
    assert good["passed"] and bad == dict(name="bad", passed=False, output="",
        message=message, line=3, column=18, start=start, end=start+len(expr)), p
