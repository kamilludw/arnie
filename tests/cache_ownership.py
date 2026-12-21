"""A cache build must preserve unrelated files and active writers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    child = subprocess.Popen(["true"])
    assert child.wait() == 0
    unrelated = root / f"pending-{child.pid}-abcdef"
    active = root / f"pending-arnie-{os.getpid()}-abcdef"
    link = root / f"pending-arnie-{child.pid}-abcdef"
    link.symlink_to(unrelated)
    unrelated.write_bytes(b"unrelated")
    active.write_bytes(b"active")
    source = root / "main.arn"
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    subprocess.run([sys.argv[1], "build", source, "-o", root / "demo",
                    "--cache", root], check=True)
    assert unrelated.exists(), "removed an unrelated pending file"
    assert unrelated.read_bytes() == b"unrelated" and link.is_symlink()
    assert active.read_bytes() == b"active"
    assert subprocess.check_output([root / "demo"]) == b"42\n"
