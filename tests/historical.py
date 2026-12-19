"""Run the historical suite unchanged against the current binaries and original examples."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    for name in ("build", "src", "tests", "tools", "docs", "VERSION", "README.md", "Makefile"):
        (root / name).symlink_to(Path(name).resolve())
    (root / "examples").symlink_to(Path("tests/legacy/examples").resolve())
    # The replay loop includes both historical scripts and the new uppercase example.
    subprocess.run([sys.argv[1], "historical", "CFLAGS=" + sys.argv[2]], cwd=root,
                   env=dict(os.environ, ARNIE_NAMES="compat"), check=True)
