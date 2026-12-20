"""Native stream scope checks beyond the frozen milestone replay."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    call = 'ioWithStream("source", NEGATIVE, ACTION)'
    prefix = """DO IT LEARN IT WELL ACTION(H: int) int
    TALK TO THE HAND H
    TAKE IT BACK H

"""
    for statement, code in [
        (f"STAY HERE N, _, _ = {call}", "E020"),
        (f"STAY HERE _, C, _ = {call}", "E020"),
        (f"STAY HERE N, _, E = {call}\n    TALK TO THE HAND N", "E010"),
        (f"STAY HERE _, C, E = {call}\n    TALK TO THE HAND C == NO CHANCE", "E010"),
        ('STAY HERE _, _, _ = ioWithStream("source", 0, ACTION)', "E010"),
        ('STAY HERE _, _, _ = ioWithStream("source", NEGATIVE)', "E021"),
        ('STAY HERE _, _, _ = ioWithStream("source", NEGATIVE, (H: int) int => H)', "E018"),
    ]:
        path.write_text(prefix + "IT'S SHOWTIME\n    " + statement + "\n")
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p
    path.write_text(prefix + f"""LEARN IT WELL PURE() int
    STAY HERE _, _, _ = {call}
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E018" in p.stderr, p
    (path.parent / "source").touch()
    path.write_text(prefix + f"""IT'S SHOWTIME
    STAY HERE N, C, E = {call}
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND C == NO CHANCE
        STAY HERE ISSUE = ioClose(N)
        WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
            TALK TO THE HAND ISSUE == IoError.Argument
    STAY HERE _, _, _ = {call}
""")
    p = subprocess.run([compiler, "run", path], cwd=tmp, capture_output=True, text=True)
    assert p.returncode == 0 and p.stdout == "1\nAFFIRMATIVE\nAFFIRMATIVE\n2\n", p

example = Path("examples/resources/scoped.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
out = subprocess.check_output([compiler, "run", example])
assert out == Path("tests/output/scoped.txt").read_bytes()
