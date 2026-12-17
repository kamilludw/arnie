"""The second root must succeed before any C is published."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp, "src")
    root.mkdir()
    for name in ("scanner.arn", "driver.arn"):
        shutil.copy(Path("src", name), root)
    shutil.copytree("src/syntax", root / "syntax")
    bad = b"IT'S SHOWTIME\n    TALK TO THE HAND missing\n"
    for name in ("driver.arn", "scanner.arn"):
        (root / name).write_bytes(bad)
        p = subprocess.run([compiler, "rebuild-c"], cwd=tmp, capture_output=True, timeout=60)
        assert p.returncode == 1 and not p.stdout, (p.returncode, p.stderr)
        assert p.stderr == f"src/{name} at byte 35: unknown name missing\n".encode(), p.stderr
    p = subprocess.run([compiler, "rebuild-c", "extra"], cwd=tmp, capture_output=True)
    assert p.returncode == 2 and not p.stdout and p.stderr.startswith(b"usage:")
