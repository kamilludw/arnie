"""A nearer project owns the imports, while private names stay in the module."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "project"
    outer = root / "API" / "OUTER"
    inner = root / "INNER"
    outer.mkdir(parents=True)
    inner.mkdir()
    (root / "main.arn").write_text("""I HAVE DETAILED FILES API.OUTER

IT'S SHOWTIME
    TALK TO THE HAND OUTER.ANSWER()
""")
    source = outer / "answer.arn"
    canonical = """I HAVE DETAILED FILES INNER

## Compute the answer.
TURN IT ON LEARN IT WELL ANSWER() int
    TAKE IT BACK INNER.DOUBLE(HALF())
"""
    original = canonical.replace("    TAKE", "  TAKE")
    source.write_text(original)
    (outer / "private.arn").write_text("LEARN IT WELL HALF() int\n    TAKE IT BACK 21\n")
    (inner / "double.arn").write_text("""## Double the input.
TURN IT ON LEARN IT WELL DOUBLE(N: int) int
    TAKE IT BACK N + N
""")
    # Neither a more distant project nor a module-local directory owns INNER.
    (root.parent / "main.arn").write_text("invalid\n")
    for folder in (root.parent, outer):
        (folder / "INNER").mkdir()
        (folder / "INNER" / "bad.arn").write_text("invalid\n")

    def fmt(*args, rc=0, error=b""):
        p = subprocess.run([compiler, "fmt", source, *args], cwd=root.parent,
                           capture_output=True, timeout=10)
        assert p.returncode == rc and error in p.stderr, p
        assert p.stdout == (canonical.encode() if not rc and "--stdout" in args else b""), p

    fmt("--stdout")
    fmt("--check", rc=1, error=b"needs formatting")
    assert source.read_text() == original
    fmt()
    assert source.read_text() == canonical
    fmt("--check")
    fmt("--stdout")
    for folder, name in [(root, "DEMO"), (outer, "DEMO.API.OUTER"), (inner, "DEMO.INNER")]:
        (folder / "arnie.mod").write_text(f"module {name}\n")
    subprocess.run([compiler, "check", root], check=True)
    fmt("--check")
    (inner / "arnie.mod").write_text("module WRONG\n")
    fmt("--stdout", rc=1, error=b"module identity mismatch")
    (inner / "arnie.mod").write_text("module DEMO.INNER\n")
    for replacement, message in [("NEGATIVE", b"E010: argument type"), ("1 +", b"E004: expected identifier")]:
        invalid = original.replace("HALF()", replacement)
        source.write_text(invalid)
        fmt(rc=1, error=message)
        assert source.read_text() == invalid
    source.write_text(canonical)
    (outer / "arnie.mod").write_text("module WRONG\n")
    fmt("--check", rc=1, error=b"module identity mismatch")
    (outer / "arnie.mod").write_text("module DEMO.API.OUTER\n")
    source = source.rename(outer / "main.arn")
    subprocess.run([compiler, "check", root], check=True)
    fmt("--check")
