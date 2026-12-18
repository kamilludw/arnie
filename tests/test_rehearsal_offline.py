"""Require an offline ordinary Makefile build in an empty working directory."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rehearsal import snapshot


class Offline(unittest.TestCase):
    def test_build(self):
        roots = [Path(name) for name in ("src", "seed", "tests/milestones")]
        before = [snapshot(root) for root in roots]
        p = subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--offline"],
                           capture_output=True, timeout=300)
        self.assertEqual(before, [snapshot(root) for root in roots])
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        self.assertEqual(json.loads(p.stdout), dict(generator="0.24.0+names.uppercase",
                                                  source_checks=12, seed_checks=5,
                                                  regression_runs=2, fallback=True))
