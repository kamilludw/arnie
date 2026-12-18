"""Test uppercase as the default in a temporary link and disposable example trees."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

import dual


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        compiler = Path(tmp) / "arnie"
        dual.build(compiler, dual.ROOT / "tools/target/scanner-names.json", rehearsal=True)
        result = subprocess.run([sys.executable, "-I", "-B", dual.ROOT / "tests/rehearsal.py", compiler])
        sys.exit(result.returncode)
