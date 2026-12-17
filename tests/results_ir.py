"""Compare multiple-result IR and bootstrap semantics, including ARC on exits."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, bad=False):
    p = subprocess.run(args, capture_output=True, timeout=30)
    if bad:
        assert p.returncode == 1 and not p.stdout and b"E" in p.stderr, p
        return p.stderr
    assert p.returncode == 0, p
    if args[0] == root / "run":
        assert p.stderr.startswith(b"ARC allocations=") and b" live=0 live_bytes=0 " in p.stderr, p
        assert p.stderr.count(b"\n") == 1, p
    else:
        assert not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    a = sys.argv[1]
    main = root / "main.arn"
    source = """WHAT THE HELL ARE YOU Problem
    Missing(string)

LEARN IT WELL pair(ok: bool) (string, Problem?)
    STAY HERE text = string.concat("a", "b")
    WHAT IF THIS IS A DREAM ok
        TAKE IT BACK text, NO CHANCE
    TAKE IT BACK text, Problem.Missing(text)

LEARN IT WELL choose(ok: bool) string?
    STAY HERE text, err = pair(ok)
    WHAT IF THIS IS A DREAM err != NO CHANCE
        TAKE IT BACK NO CHANCE
    TAKE IT BACK text

IT'S SHOWTIME
    STAY HERE _, _ = pair(NEGATIVE)
    STAY HERE word = choose(AFFIRMATIVE)
    WHAT IF THIS IS A DREAM word != NO CHANCE
        TALK TO THE HAND word
    TALK TO THE HAND NO CHANCE == choose(NEGATIVE)
"""
    for old, new in [("TAKE IT BACK NO CHANCE", 'STAY HERE _ = "ignored"'),
                     ("err != NO CHANCE", "err == NO CHANCE"),
                     ("text, err =", "text, _ ="),
                     ("text, err =", "text, ="),
                     ("TAKE IT BACK text, NO CHANCE", "TAKE IT BACK 1, NO CHANCE")]:
        main.write_text(source.replace(old, new))
        for action in ("ir", "ir-opt", "emit-ir"):
            assert run(a, action, main, bad=True) == run(a, "check", main, bad=True)
    main.write_text(source)
    run(a, "fmt", main, "--check")
    for action in ("ir", "ir-opt", "emit-ir", "emit-c"):
        data = run(a, action, main)
        assert data == run(a, action, main)
        if action.startswith("ir"):
            assert b"call pair" in data
            continue
        c = root / "out.c"
        c.write_bytes(data)
        run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined", c, "-o", root / "run")
        assert run(root / "run") == b"ab\nAFFIRMATIVE\n"

    cases = [
        """IT'S SHOWTIME
    STAY HERE a: int? = (NO CHANCE)
    TALK TO THE HAND a == NO CHANCE
""",
        """WHAT'S IN THIS Box
    x: int?

IT'S SHOWTIME
    STAY HERE b = Box(x = NO CHANCE)
    TALK TO THE HAND b.x == NO CHANCE
""",
        """WHAT'S IN THIS Box
    x: Text?

WHAT'S IN THIS Text
    word: string

IT'S SHOWTIME
    STAY HERE b = Box(x = Text(word = string.concat("a", "b")))
    STAY HERE item = b.x
    WHAT IF THIS IS A DREAM item != NO CHANCE
        TALK TO THE HAND item.word == "ab"
""",
    ]
    for program in cases:
        main.write_text(program)
        run(a, "check", main)
        c.write_bytes(run(a, "emit-ir", main))
        run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined", c, "-o", root / "run")
        assert run(root / "run") == b"AFFIRMATIVE\n"
    main.write_text(cases[1].replace("int?", "Box?"))
    assert run(a, "emit-ir", main, bad=True) == run(a, "check", main, bad=True)

    main.write_text("""DO IT LEARN IT WELL step(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

DO IT LEARN IT WELL sequence() (int, int, int)
    TAKE IT BACK step(1), step(2), step(3)

LEARN IT WELL forward(n: int, s: string?) (int, string?)
    WHAT IF THIS IS A DREAM n > 0
        TAKE IT BACK forward(n - 1, s)
    TAKE IT BACK n, s

IT'S SHOWTIME
    LIQUID METAL first: int, _, third = sequence()
    first += third
    TALK TO THE HAND first
    STAY HERE _, text = forward(100, string.concat("left", "right"))
    WHAT IF THIS IS A DREAM text != NO CHANCE
        TALK TO THE HAND text
""")
    run(a, "fmt", main, "--check")
    c.write_bytes(run(a, "emit-ir", main))
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined", c, "-o", root / "run")
    assert run(root / "run") == b"1\n2\n3\n4\nleftright\n"
