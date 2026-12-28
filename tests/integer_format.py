"""Compare every decimal output byte with Python and check generated C."""
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=60)
    assert p.returncode == status, p
    if status:
        assert not p.stdout and p.stderr, p
        return p.stderr
    assert not p.stderr, p
    return p.stdout


def exercise(program, expected, action):
    src.write_text(program)
    canonical = run(compiler, "fmt", src, "--stdout")
    src.write_bytes(canonical)
    run(compiler, "fmt", src, "--check")
    assert run(compiler, "fmt", src, "--stdout") == canonical
    generated = run(compiler, action, src)
    assert generated == run(compiler, action, src)
    code.write_bytes(generated)
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", code, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=30)
    assert p.returncode == 0 and p.stdout == expected, p
    report = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n", p.stderr)
    assert report, p
    allocations, retains, releases = map(int, report.groups())
    assert allocations + retains == releases
    if b'%lld' in generated:
        generic.append((action, program.splitlines()[-1]))


low, high = -(2**63), 2**63 - 1
rng = random.Random(9986)
values = sorted({low, low + 1, high - 1, high, 0}
                | {sign * (10**power + delta) for power in range(19)
                   for sign in (-1, 1) for delta in (-1, 0, 1)}
                | {rng.randint(low, high) for _ in range(128)})
program = r'''LEARN IT WELL LABEL(N: int) string
    TAKE IT BACK string.fromInt(N)

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL SHOW(N: int) void
    STAY HERE S = LABEL(N)
    TALK TO THE HAND N
    TALK TO THE HAND "{N}\0{S}/{N}"
    TALK TO THE HAND S
    TAKE IT BACK

IT'S SHOWTIME
    TALK TO THE HAND "{MARK(-10)}{MARK(11)}"
''' + "".join(f"    SHOW({n})\n" for n in values)
expected = b"-10\n11\n-1011\n" + b"".join(
    f"{n}\n{n}\0{n}/{n}\n{n}\n".encode() for n in values)

if len(sys.argv) < 3:
    sys.exit("usage: integer_format.py COMPILER ACTION...")

compiler = Path(sys.argv[1]).resolve()
generic = []
with tempfile.TemporaryDirectory() as folder:
    src, code, exe = (Path(folder) / name for name in ("main.arn", "main.c", "run"))
    for expr, diagnostic in (("string.fromInt(AFFIRMATIVE)", b":2:37: E010: expected int"),
                             ("string.fromInt(1", b":2:22: E021: expected ')'"),
                             ("string.fromInt(MISSING)", b":2:37: E007: unknown local")):
        src.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n")
        assert diagnostic in run(compiler, "check", src, status=1)
    for action in sys.argv[2:]:
        exercise(program, expected, action)
        for expr in ("-10", '"{-10}"', "string.fromInt(-10)"):
            exercise(f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n", b"-10\n", action)
    print(len(values), "signed values matched Python on", *sys.argv[2:])
    assert not generic, ("general decimal formatting remains", generic)
