"""Require full execution and preservation of the legacy checkout."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from rehearsal import snapshot


class Rehearsal(unittest.TestCase):
    def test_corpus(self):
        roots = [Path(p) for p in ("examples", "tests/output", "tools/example-choices", "seed", "src")]
        separate = Path("tools/example-names.json")
        decisions = separate.read_bytes()
        reviews = [separate, *roots[2].glob("*.json")]
        self.assertGreaterEqual(len(reviews), 15)
        choices = sum(len(json.loads(path.read_text())) for path in reviews)
        self.assertGreaterEqual(choices, 16)
        original = [snapshot(root) for root in roots]
        count = len(list(roots[0].glob("*.arn")))
        self.assertGreaterEqual(count, 109)
        p = subprocess.run([sys.executable, "-B", "tools/rehearse.py"], capture_output=True, timeout=300)
        self.assertEqual(decisions, separate.read_bytes())
        self.assertEqual(original, [snapshot(root) for root in roots])
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        self.assertEqual(json.loads(p.stdout), dict(examples=count, reviews=len(reviews), choices=choices,
                                                  repeat_previews=count, uppercase_runs=count, legacy_runs=count))
