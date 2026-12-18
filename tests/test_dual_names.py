"""Exercise the standalone opt-in link with no compiler on PATH for checking."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from dual_cache import exercise as exercise_cache
from dual_names import exercise
from dual_parity import exercise as exercise_parity


class DualNames(unittest.TestCase):
    def test_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp, "two grammars")
            build = [sys.executable, "-B", "tools/dual.py", "--choices",
                     "tools/target/scanner-names.json", "-o", binary]
            subprocess.run(build, check=True, timeout=240)
            original = binary.read_bytes()
            exercise(binary)
            exercise_cache(binary)
            exercise_parity(binary)
            for mode, source in [("--names=legacy", "examples/namemode.arn"),
                                 ("--names=uppercase", "tools/target/namemode.arn")]:
                with self.subTest(mode=mode):
                    subprocess.run([binary, mode, "check", source], check=True,
                                   env=dict(os.environ, PATH=tmp), timeout=20)
                    subprocess.run([binary, mode, "fmt", source, "--check"], check=True, timeout=20)
                    got = subprocess.check_output([binary, mode, "run", source], timeout=20)
                    self.assertEqual(got, Path("tests/output/namemode.txt").read_bytes())
            again = subprocess.run(build, capture_output=True, timeout=20)
            self.assertEqual(again.returncode, 2)
            self.assertIn(b"already exists", again.stderr)
            self.assertEqual(binary.read_bytes(), original)
