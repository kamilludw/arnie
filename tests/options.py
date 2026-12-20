"""Declarative command arguments in native programs."""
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
    path = Path(d) / "main.arn"
    for call, code in [
        ('ioOptions(1, [])', 'E010'),
        ('ioOptions("p", [1])', 'E010'),
        ('ioOptions("p")', 'E021'),
        ('ioOptions("p", [], )', 'E021'),
    ]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _, _, _, _, _, _ = " + call + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _, _, _, _, _ = ioOptions("p", [])
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    path.write_text("""IT'S SHOWTIME
    STAY HERE V, _, _, _, _, E = ioOptions("p", [])
    TALK TO THE HAND list.length(V)
""")
    invoke("check", path, error="E010")
    program = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

IT'S SHOWTIME
    STAY HERE _, _, _, KIND, ITEM, ERR = ioOptions(MARK("tool"), [MARK("--one"), "--two=ARG"])
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND KIND
        TALK TO THE HAND ITEM
    I GUESS NOT
        TALK TO THE HAND ERR == IoError.Encoding
"""
    for i, schema in enumerate([[], ["--one", "--one=X"], ["--help"], ["-x"], ["X", "X"],
                                ["--out="], [f"--a{j}" for j in range(256)],
                                [f"--a{j}" for j in range(257)]]):
        program += f"""    STAY HERE _, _, _, _, _, E{i} = ioOptions("p", {str(schema).replace("'", '"')})
    WHAT IF THIS IS A DREAM E{i} != NO CHANCE
        TALK TO THE HAND E{i} == IoError.Argument
    I GUESS NOT
        TALK TO THE HAND NEGATIVE
"""
    path.write_text(program)
    assert invoke("fmt", path, "--stdout") == program
    exe = Path(d) / "probe"
    invoke("build", path, "-o", exe)
    for args, outcome in [([], "ok\n\n"), (["--one=yes"], "unexpected\n--one\n"),
                          (["--two", "--one"], "missing\n--two\n"),
                          ([b"\xff"], "AFFIRMATIVE\n")]:
        p = subprocess.run([exe, *args], capture_output=True, text=True, timeout=5)
        assert not p.returncode and not p.stderr, p
        assert p.stdout == ("tool\n--one\n" + outcome + "NEGATIVE\n" +
                            "AFFIRMATIVE\n" * 5 + "NEGATIVE\nAFFIRMATIVE\n"), p

example = "examples/cli/greet.arn"
invoke("fmt", example, "--check")
assert invoke("run", example, "--", "--wave", "Ada") == Path("tests/output/greet.txt").read_text()
assert invoke("run", example, "--", "--help") == "Usage: greet [--wave] NAME [--help]\n"
