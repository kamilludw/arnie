"""Directory enumeration can fail before the first source is selected."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
failures = []
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "main.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
    count = 0
    for limit, commands in [(128, [("ir", ".")]),
                            (10000, [("check", "."), ("build", ".", "-o", "app")])]:
        while count < limit:
            (root / f"{count}.arn").touch()
            count += 1
        for args in commands:
            p = subprocess.run([compiler, *args], cwd=root, capture_output=True)
            expected = f".:1:1: E008: module graph exceeds {limit} files\n".encode()
            if p.returncode != 1 or p.stdout or p.stderr != expected:
                failures.append(p)
assert not failures, failures
