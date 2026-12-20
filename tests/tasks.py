"""Lexical task scope checks for both native frontends."""
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
definitions = """WHAT THE HELL ARE YOU FAILURE
    BAD

LEARN IT WELL STEP(N: int) int
    STAY HERE S = "{N}!"
    TAKE IT BACK N + string.length(S)

LEARN IT WELL PAIR() (int, FAILURE?)
    TAKE IT BACK 1, NO CHANCE

LEARN IT WELL MAYBE() int?
    TAKE IT BACK 9

LEARN IT WELL TEXT() string
    TAKE IT BACK "ok"

DO IT LEARN IT WELL SHOW() int
    TALK TO THE HAND 1
    TAKE IT BACK 1

"""
scope = "    HE HAD TO SPLIT\n"
one = "        STAY HERE A = STEP(1)\n"
pair = "        STAY HERE A, E = PAIR()\n"
read = "    TALK TO THE HAND A\n"
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    entry = definitions + "IT'S SHOWTIME\n"
    for body, code in [
        (scope + read, "E002"),
        (scope + "        TALK TO THE HAND 1\n", "E003"),
        (scope + one + "        STAY HERE B = STEP(A)\n", "E007"),
        (scope + one * 2, "E009"),
        (scope + one.replace("STEP(1)", "SHOW()"), "E018"),
        (scope + one.replace("STEP(1)", "TEXT()"), "E010"),
        (scope + one.replace("STEP(1)", "STEP(AFFIRMATIVE)"), "E010"),
        (scope + one.replace("A =", "A: bool ="), "E010"),
        (scope + one.replace("STEP(1)", "MAYBE()") + read, "E010"),
        (scope + one.replace("A = STEP(1)", "A: int = MAYBE()"), "E010"),
        (scope + one.replace("STAY HERE A", "LIQUID METAL _"), "E004"),
        (scope + pair + read, "E010"),
        (scope + pair.replace("A,", "_,"), "E020"),
        (scope + pair.replace(", E", ", _"), "E020"),
        (scope + one.replace("A =", "_ =") * 33, "E008"),
        ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        HE HAD TO SPLIT\n    " +
         one + "        TALK TO THE HAND A\n" + read, "E007"),
    ]:
        path.write_text(entry + body)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, (p, body)
    path.write_text(definitions + """LEARN IT WELL NEST(N: int) int
    HE HAD TO SPLIT
        STAY HERE X = STEP(N)
    TAKE IT BACK X

IT'S SHOWTIME
    LIQUID METAL N = 1
    HE HAD TO SPLIT
        LIQUID METAL A: int = NEST(N)
""" + one.replace("A =", "_ =") * 31 + """    A += 1
    TALK TO THE HAND A
""")
    def run(*args):
        return subprocess.run(args, capture_output=True, text=True, check=True, timeout=30)

    run(compiler, "fmt", path, "--check")
    source = run(compiler, "emit-c", path).stdout
    for mode in ("", "#define ARNIE_ARC_STATS", """
#include <pthread.h>
#define pthread_create(...) 1
#define pthread_join(...) (abort(),0)
"""):
        c = path.with_suffix(".c")
        c.write_text(mode + "\n" + source)
        exe = path.with_suffix("")
        run("cc", "-std=c17", "-fsanitize=address,undefined", c, "-o", exe)
        p = run(exe)
        assert p.stdout == "4\n", p
        if "ARC_STATS" in mode:
            assert "live=0 " in p.stderr, p
        else:
            assert not p.stderr, p

    path.write_text(entry + scope + """        STAY HERE X: int? = STEP(1)
        STAY HERE Y: int? = MAYBE()
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
    WHAT IF THIS IS A DREAM Y != NO CHANCE
        TALK TO THE HAND Y
""")
    assert run(compiler, "run", path).stdout == "3\n9\n"

    # The native test runner updates a diagnostic location on checked math.
    # Both workers may do this at the same time. Inspect the C fed to cc.
    path.write_text(definitions + """COME OVER AND FIND OUT "locations"
    HE HAD TO SPLIT
        STAY HERE A = STEP(1)
        STAY HERE B = STEP(2)
    NO FEAR A + B == 7
""")
    cc = path.parent / "cc"
    cc.write_text('#!/bin/sh\ntee "$TRACE" | "$COMPILER" "$@"\n')
    cc.chmod(0o700)
    env = dict(os.environ, TRACE=str(c), COMPILER=shutil.which("cc"), PATH=d + ":" + os.environ["PATH"])
    subprocess.run([compiler, "test", path], check=True, env=env)
    assert "_Thread_local int column" in c.read_text()
    assert "_Thread_local size_t start,end" in c.read_text()
example = Path("examples/tasks/ordered.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
out = subprocess.check_output([compiler, "run", example])
assert out == Path("tests/output/ordered.txt").read_bytes()
