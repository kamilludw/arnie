"""Exercise manifest test selection on one native driver."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(*args, error=None, status=1):
    p = subprocess.run([compiler, *args], cwd=root, capture_output=True, timeout=30)
    if error:
        assert p.returncode == status and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    main = root / "main.arn"
    main.write_text("""LEARN IT WELL EXPECTED() int
    TAKE IT BACK 42

IT'S SHOWTIME
    TALK TO THE HAND EXPECTED()
""")
    (root / "arnie.mod").write_text("module DEMO\nasset icon\n")
    icon = root / "icon"
    icon.write_bytes(b"x")
    lib = root / "UTIL"
    lib.mkdir()
    identity = lib / "arnie.mod"
    identity.write_text("module DEMO.UTIL\n")
    (lib / "lib.arn").write_text("""## Return the answer.
TURN IT ON LEARN IT WELL ANSWER() int
    TAKE IT BACK 42
""")
    icon.unlink()
    run("check", ".", error=b"./main.arn:1:1: E007")
    icon.write_bytes(b"x")
    production = run("emit-c", ".")
    cache = ("--cache", "cache")
    run("build", ".", "-o", "app", *cache)
    z = root / "z_test.arn"
    z.write_text('COME OVER AND FIND OUT "last"\n    NO FEAR AFFIRMATIVE\n')
    a = root / "a_test.arn"
    canonical = """I HAVE DETAILED FILES UTIL

COME OVER AND FIND OUT "first"
    NO FEAR UTIL.ANSWER() == EXPECTED()
    STAY HERE ICON = bytes.asset("icon")
    NO FEAR ICON != NO CHANCE
"""
    a.write_text(canonical)
    both = b"PASS first\nPASS last\n2 passed, 0 failed\n"
    assert run("test", ".") == run("test", "main.arn", "--deterministic") == both
    assert run("test", a) == b"PASS first\n1 passed, 0 failed\n"
    assert json.loads(run("test", z, "--json"))["passed"] == 1
    run("check", a)
    run("run", a, error=b"E007")
    run("build", a, "-o", "app", error=b"E007")
    assert run("emit-c", "main.arn") == production
    if "--manifest" in sys.argv:
        report = json.loads(run("build", ".", "-o", "app", "--manifest"))
        assert set(report["inputs"]) == {"main.arn", "icon", "arnie.mod"}, report
    alias = root / "alias"
    os.link(a, alias)
    run("build", ".", "-o", alias, error=b"same file as source", status=2)
    assert a.read_text() == canonical

    z.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
    run("test", ".", error=b"z_test.arn:1:")
    run("test", z, error=b"E009: duplicate entry point")
    run("fmt", z, "--stdout", error=b"E009")
    z.write_text('COME OVER AND FIND OUT "bad"\n    NO FEAR UNKNOWN()\n')
    run("test", ".", error=b"z_test.arn:2:")
    run("check", z, error=b"E019")
    assert run("test", a) == b"PASS first\n1 passed, 0 failed\n"
    assert run("explain", ".", *cache) == b"hit root\n"
    assert run("emit-c", ".") == production
    assert run("run", ".") == b"42\n"
    run("check", "main.arn")
    run("fmt", main, "--check")
    others = (main.read_bytes(), z.read_bytes())
    a.write_text(canonical.replace("    ", "  "))
    assert run("fmt", a, "--stdout") == canonical.encode()
    run("fmt", a)
    run("fmt", a, "--check")
    assert a.read_text() == canonical and others == (main.read_bytes(), z.read_bytes())
    identity.write_text("module WRONG\n")
    for action in [("test", a), ("fmt", a, "--stdout")]:
        run(*action, error=b"module identity mismatch")
    identity.write_text("module DEMO.UTIL\n")
    icon.unlink()
    run("fmt", a, "--check", error=b"E007")
    run("test", a, error=b"E007")
    icon.write_bytes(b"x")
    z.rename(root / "extra.arn")
    run("check", ".", error=b"main.arn")
    run("test", a, error=b"main.arn")
    (root / "extra.arn").unlink()
    z.symlink_to(a)
    run("test", ".", error=b"regular module source")
    z.unlink()
    main.write_text("IT'S SHOWTIME\n    TALK TO THE HAND ONLY_IN_TEST()\n")
    z.write_text("LEARN IT WELL ONLY_IN_TEST() int\n    TAKE IT BACK 42\n")
    run("check", ".", error=b"E019")
    run("build", "main.arn", "-o", "app", *cache, error=b"E019")
    main.write_text("## Expected answer.\nTURN IT ON LEARN IT WELL EXPECTED() int\n    TAKE IT BACK 42\n")
    z.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    run("test", ".", error=b"E009")
    run("fmt", main, "--check")
    main.unlink()
    run("test", ".", error=b"main.arn")
    run("test", a, error=b"main.arn")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "arnie.mod").write_text("module MEASURE\n")
    (root / "main.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    sub = root / "SUB"
    sub.mkdir()
    (sub / "arnie.mod").write_text("module MEASURE.SUB\n")
    private = sub / "main.arn"
    public = sub / "other_test.arn"
    private.write_text("LEARN IT WELL BASE() int\n    TAKE IT BACK 42\n")
    public.write_text("## Return an answer.\nTURN IT ON LEARN IT WELL ANSWER() int\n    TAKE IT BACK BASE()\n")
    for source in (private, public):
        run("fmt", source, "--check")
        assert run("fmt", source, "--stdout") == source.read_bytes()

# Include main and its inline case in the graph limit and sort by filename.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "arnie.mod").write_text("module DEMO\n")
    (root / "main.arn").write_text("""IT'S SHOWTIME
    TALK TO THE HAND 42

COME OVER AND FIND OUT "inline"
    NO FEAR AFFIRMATIVE
""")
    for i in reversed(range(127)):
        (root / f"a{i:03}_test.arn").write_text(
            f'COME OVER AND FIND OUT "n{i}"\n    NO FEAR AFFIRMATIVE\n')
    report = json.loads(run("test", ".", "--json"))
    names = [case["name"] for case in report["tests"]]
    assert names == ["inline"] + [f"n{i}" for i in range(127)] and report["passed"] == 128
    (root / "overflow_test.arn").write_text('COME OVER AND FIND OUT "extra"\n    NO FEAR NEGATIVE\n')
    run("test", ".", error=b"E008")
    run("test", "main.arn", error=b"E008")
    assert run("test", "a000_test.arn") == b"PASS n0\nPASS inline\n2 passed, 0 failed\n"
    assert run("run", ".") == b"42\n"
