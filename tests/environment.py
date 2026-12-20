"""Checked native environment reads, including ARC on repeated lookup."""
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
        ('STAY HERE _, _, _ = ioLookupEnv(1)', "E010"),
        ('STAY HERE _, _, _ = ioLookupEnv()', "E021"),
        ('STAY HERE _, _, _ = ioLookupEnv("A", "B")', "E021"),
        ('STAY HERE V, _, _ = ioLookupEnv("A")', "E020"),
        ('STAY HERE V, _, E = ioLookupEnv("A")\n    TALK TO THE HAND V', "E010"),
        ('STAY HERE _, F, E = ioLookupEnv("A")\n    TALK TO THE HAND F', "E010"),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _, _ = ioLookupEnv("A")
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    program = """DO IT LEARN IT WELL MARK(KEY: string) string
    TALK TO THE HAND KEY
    TAKE IT BACK KEY

IT'S SHOWTIME
    STAY HERE VALUE, FOUND, ERR = ioLookupEnv(string.concat(MARK("A"), MARK("B")))
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND FOUND
        TALK TO THE HAND VALUE
    STAY HERE ZERO = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM ZERO != NO CHANCE
        REPEAT NAME in ["", "A=B", "AB{ZERO}C"]
            STAY HERE _, _, BAD = ioLookupEnv(NAME)
            WHAT IF THIS IS A DREAM BAD != NO CHANCE
                TALK TO THE HAND BAD == IoError.Argument
    LIQUID METAL I = 0
    REPEAT I < 10000
        STAY HERE V, OK, E = ioLookupEnv("AB")
        WHAT IF THIS IS A DREAM E == NO CHANCE
            WHAT IF THIS IS A DREAM OK && V == "é=1"
                I += 1
            I GUESS NOT
                ioStatus(1)
                I += 1
        I GUESS NOT
            ioStatus(1)
            I += 1
    TALK TO THE HAND I
"""
    path.write_text(program)
    assert invoke("fmt", path, "--stdout") == program
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", root / "probe"],
                   input=c, text=True, check=True)
    p = subprocess.run(["./probe"], cwd=root, env={"PATH": "/usr/bin:/bin", "ab": "other", "AB": "é=1"},
                       capture_output=True, timeout=10, text=True, check=True)
    assert " live=0 live_bytes=0 " in p.stderr and p.stderr.count("\n") == 1, p
    assert p.stdout.splitlines() == ["A", "B", "AFFIRMATIVE", "é=1"] + ["AFFIRMATIVE"] * 3 + ["10000"], p

    example = "examples/environment/main.arn"
    invoke("fmt", example, "--check")
    invoke("build", example, "-o", root / "example")
    p = subprocess.run([root / "example"], env={"ARNIE_LABEL": ""}, text=True,
                       capture_output=True, timeout=5, check=True)
    assert not p.stderr and p.stdout == Path("tests/output/environment.txt").read_text(), p
