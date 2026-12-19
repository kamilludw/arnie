"""The two staged uppercase translations must survive rebuilds and recovery."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rehearsal import snapshot


class RehearsalRoots(unittest.TestCase):
    def test_stages(self):
        roots = [Path(name) for name in ("src", "seed", "tests/milestones")]
        original = [snapshot(root) for root in roots]
        p = subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--roots"],
                           capture_output=True, timeout=300)
        self.assertEqual(original, [snapshot(root) for root in roots])
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        self.assertEqual(json.loads(p.stdout), dict(stages=3, recovered=True, regression_runs=4,
                                                  seed_tampers=2, source_tampers=2,
                                                  bundle_sha256="13522bfe898b36873d6fdee3edc7369c9a8dc200d0fb2112db5cd34ba09c6656"))
