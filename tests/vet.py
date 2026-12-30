"""Advisory isolation, source positions, examples and optional paired timings."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

compiler = sys.argv[1]


def run(*args, status=0):
    p = subprocess.run([compiler, *args], capture_output=True)
    assert p.returncode == status, p
    if status == 0:
        assert not p.stderr, p
    return p


with tempfile.TemporaryDirectory() as d:
    source = Path(d, "main.arn")
    source.write_bytes(b"""IT'S SHOWTIME
    # STAY HERE _ = ioClose(1)
    TALK TO THE HAND string.concat("", "ok")
    TALK TO THE HAND string.concat(" ", " ")
    TALK TO THE HAND ioClose(1) == NO CHANCE
""".replace(b"\n", b"\r\n"))
    before = source.read_bytes()
    for operand in (d, source):
        result = run("vet", operand)
        assert result.stdout == f"{source}:3:22: V003: concatenating an empty string, use the other operand\n".encode(), result
    assert source.read_bytes() == before
    run("vet", source, "--stats", status=2)
    run("vet", Path(d, "missing.arn"), status=2)
    source.write_bytes(before + b"    STAY HERE X =\n")
    invalid = run("vet", source, status=1)
    assert not invalid.stdout and invalid.stderr == run("check", source, status=1).stderr

example = "examples/vet/main.arn"
assert run("fmt", example, "--stdout").stdout == Path(example).read_bytes()
assert run("run", example).stdout == Path("tests/output/vet.txt").read_bytes()
assert run("vet", example).stdout.count(b"V003:") == 1

if "--measure" in sys.argv:
    for path in (example, "src/scanner.arn"):
        commands = ["check", "vet"]
        args = ["--legacy-names"] if path == "src/scanner.arn" else []
        expected = {cmd: run(*args, cmd, path).stdout for cmd in commands}
        samples = {cmd: [] for cmd in commands}
        for i in range(9):
            for cmd in commands:
                start = time.perf_counter_ns()
                assert run(*args, cmd, path).stdout == expected[cmd]
                samples[cmd].append((time.perf_counter_ns() - start) / 1e6)
            commands.reverse()
        for cmd, values in samples.items():
            print(path, cmd, statistics.median(values), values)

with tempfile.TemporaryDirectory() as d:
    source = Path(d, "main.arn")

    def verify_return(body, lines, result="int"):
        source.write_text(f"""DO IT LEARN IT WELL SELECT(INPUT: int) {result}
    STAY HERE H, ERR = ioReader("main.arn")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK {("0, 0" if result == "(int, int)" else "INPUT")}
{body}

IT'S SHOWTIME
    TALK TO THE HAND 0
""")
        run("check", source)
        p = run("vet", source)
        assert p.stdout == b"".join(
            f"{source}:{line}:{col}: V004: locally opened handle may be closed on return, keep it in the opening function\n".encode()
            for line, col in lines
        ), p

    verify_return("""    STAY HERE A = (H)
    STAY HERE B = A
    TAKE IT BACK INPUT, (B)""", [(7, 25)], "(int, int)")
    verify_return("""    LIQUID METAL X = INPUT
    WHAT IF THIS IS A DREAM INPUT > 0
        X = H
    I GUESS NOT
        X = INPUT
    TAKE IT BACK X""", [(10, 18)])
    verify_return("""    LIQUID METAL X = H
    WHAT IF THIS IS A DREAM INPUT > 0
        X = INPUT
    TAKE IT BACK X""", [(8, 18)])
    verify_return("""    LIQUID METAL X = INPUT
    WHAT IF THIS IS A DREAM INPUT > 0
        X = H
        TAKE IT BACK 0
    TAKE IT BACK X""", [])
    verify_return("""    LIQUID METAL X = H
    X = INPUT
    TAKE IT BACK X""", [])
    verify_return("""    STAY HERE N, BAD = ioOffset(H)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TAKE IT BACK INPUT
    TAKE IT BACK N""", [])
    verify_return("""    STAY HERE MAYBE: int? = H
    TAKE IT BACK MAYBE""", [(6, 18)], "int?")
    verify_return("""    LIQUID METAL X = INPUT
    REPEAT INPUT > 0
        X = H
        ABORT MISSION
    TAKE IT BACK X""", [(9, 18)])
    original = source.read_text()
    for bad in ("    TALK TO THE HAND 1 + \"bad\"", "    STAY HERE BROKEN ="):
        source.write_text(original + bad + "\n")
        p = run("vet", source, status=1)
        assert not p.stdout and p.stderr == run("check", source, status=1).stderr, p

    for call in ('ioReader("a")', 'ioWriter("a")', 'ioTcpListen(0)', 'ioTcpConnect(1, 0)',
                 'ioTcpAccept(1, 0)', 'ioSqlOpen(":memory:")', 'ioSqlPrepare(1, "SELECT 1")',
                 'ioSqlPool(":memory:", 1)', 'ioSqlPoolStrict(":memory:", 1)', 'ioSqlRequest(1, 0)', 'ioSqlCheckout(1)'):
        source.write_text(f"""DO IT LEARN IT WELL OPEN() int
    STAY HERE H, ERR = {call}
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 0
    TAKE IT BACK H

IT'S SHOWTIME
    TALK TO THE HAND 0
""")
        assert run("vet", source).stdout.startswith(f"{source}:5:18: V004:".encode()), call
