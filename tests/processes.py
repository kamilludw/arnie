"""Native argv, environment, capture and checked failures."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], text=True, capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert not p.returncode and not p.stderr, p.stderr
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    for statement, code in [
        ('STAY HERE _, _, _, _ = ioRun("bad", [], 1)', "E010"),
        ('STAY HERE _, _, _, _ = ioRun([], [1], 1)', "E010"),
        ('STAY HERE _, _, _, _ = ioRun([], [], "bad")', "E010"),
        ('STAY HERE _, _, _, _ = ioRun([], [])', "E021"),
        ('STAY HERE _, _, _, _ = ioRun([], [], 1, )', "E021"),
        ('STAY HERE N, _, _, _ = ioRun([], [], 0)', "E020"),
        ('STAY HERE _, B, _, E = ioRun([], [], 0)\n    TALK TO THE HAND bytes.length(B)', "E010"),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _, _, _ = ioRun([], [], 0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    program = """DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK A

IT'S SHOWTIME
    STAY HERE N, B, CUT, E = ioRun([MARK("/usr/bin/printf"), "abc"], [MARK("A=")], 3)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND bytes.length(B)
        TALK TO THE HAND CUT
    STAY HERE _, EMPTY, MORE, OK = ioRun(["/bin/echo"], [], 0)
    WHAT IF THIS IS A DREAM OK == NO CHANCE
        TALK TO THE HAND bytes.length(EMPTY)
        TALK TO THE HAND MORE
    STAY HERE SIG, _, _, BAD = ioRun(["/bin/sh", "-c", "kill -TERM $$"], [], 65536)
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TALK TO THE HAND SIG
    STAY HERE ZERO = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM ZERO != NO CHANCE
        STAY HERE _, _, _, INVALID = ioRun(["/bin/echo", ZERO], [], 1)
        WHAT IF THIS IS A DREAM INVALID != NO CHANCE
            TALK TO THE HAND INVALID == IoError.Argument
"""
    failures = [
        ('[], [], 1', 'Argument'), ('[""], [], 1', 'Path'),
        ('["/bin/echo"], ["X"], 1', 'Argument'),
        ('["/bin/echo"], ["=value"], 1', 'Argument'),
        ('["/bin/echo"], ["X=1", "X=2"], 1', 'Argument'),
        ('["/bin/echo"], [], -1', 'Argument'),
        ('["/bin/echo"], [], 65537', 'Argument'),
        ('["echo"], ["PATH=/bin"], 1', 'Open'),
    ]
    entries = ", ".join(f'"K{i}="' for i in range(257))
    failures.append((f'["/bin/echo"], [{entries}], 1', 'Argument'))
    for i, (args, kind) in enumerate(failures):
        program += f"""    STAY HERE _, _, _, ERR{i} = ioRun({args})
    WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
        TALK TO THE HAND ERR{i} == IoError.{kind}
"""
    path.write_text(program)
    assert invoke("fmt", path, "--stdout") == program
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", root / "probe"],
                   input=c, text=True, check=True)
    p = subprocess.run(["./probe"], cwd=root, capture_output=True, timeout=10, text=True, check=True)
    assert " live=0 live_bytes=0 " in p.stderr and p.stderr.count("\n") == 1, p
    assert p.stdout.splitlines() == ["/usr/bin/printf", "A=", "0", "3", "NEGATIVE",
                                     "0", "AFFIRMATIVE", "143"] + ["AFFIRMATIVE"] * (1 + len(failures)), p

example = "examples/processes/capture.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/capture.txt").read_text()
