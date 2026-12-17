"""Ordinary programs can evaluate flat chains beyond the explicit IR recursion cap."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class FlatArithmetic(unittest.TestCase):
    def test_order_and_explicit_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "chain.arn"
            prefix = ("DO IT LEARN IT WELL mark(n: int) int\n    TALK TO THE HAND n\n"
                      "    TAKE IT BACK n\n\nIT'S SHOWTIME\n    TALK TO THE HAND ")
            chain = "mark(200) - " + " - ".join(["1"] * 140) + " + mark(2) * 3"
            p.write_text(prefix + chain + "\n")
            def run(action):
                return subprocess.run(["build/arnie", action, p], capture_output=True, timeout=20)
            result = run("run")
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"200\n2\n66\n", b""))
            explicit = run("emit-ir")
            self.assertEqual((explicit.returncode, explicit.stdout), (1, b""))
            self.assertIn(b"unsupported IR body", explicit.stderr)
            for suffix, code in [(" + NEGATIVE", b"E010"), (" + 1 / 0", b"E012")]:
                p.write_text(prefix + chain + suffix + "\n")
                rejected = run("run")
                self.assertEqual((rejected.returncode, rejected.stdout), (1, b""))
                self.assertIn(code, rejected.stderr)
