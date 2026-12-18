"""Every discovered case belongs to exactly one replay or ordinary group."""
import json
import os
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest

from rehearsal import snapshot


class DiscoveryReplay(unittest.TestCase):
    def test_inventory(self):
        from discovery_replay import classify
        with self.assertRaisesRegex(ValueError, "unclassified"):
            classify(["a", "b"], {"legacy": ["a"]})
        with self.assertRaisesRegex(ValueError, "duplicated"):
            classify(["a"], {"legacy": ["a"], "checkout": ["a"]})
        with self.assertRaisesRegex(ValueError, "stale"):
            classify(["a"], {"legacy": ["a", "b"]})

        for module in ("test_discovery_replay", "test_history_replay", "test_rehearsal",
                       "test_rehearsal_offline", "test_rehearsal_roots"):
            with self.subTest(module=module), self.assertRaisesRegex(ValueError, "recursive"):
                classify([module], {"legacy": [module]})
        with tempfile.TemporaryDirectory() as empty:
            blocked = subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--discovery"],
                                     env=dict(os.environ, ARNIE_DISCOVERY_REPLAY="1", PATH=empty),
                                     capture_output=True, timeout=10)
            self.assertEqual(blocked.returncode, 2)
            self.assertIn(b"nested rehearsal", blocked.stderr)

    def test_replay(self):
        roots = [Path(name) for name in ("src", "seed", "examples", "tests")]
        before = [snapshot(root) for root in roots]
        p = subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--discovery"],
                           capture_output=True, timeout=480)
        self.assertEqual(before, [snapshot(root) for root in roots])
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        data = json.loads(p.stdout)
        groups = data["groups"]
        all_cases = [case for tests in groups.values() for case in tests]
        self.assertEqual(len(set(all_cases)), len(all_cases))
        self.assertGreaterEqual(len(all_cases), 304)
        self.assertEqual({case.split(".")[0] for case in all_cases},
                         {p.stem for p in Path("tests").glob("test_*.py")})
        self.assertEqual(sorted(data["passed"]), sorted(groups["legacy"]))
        self.assertGreaterEqual(len(data["passed"]), 200)
        for category, required in {
            "legacy": ["test_comparisons", "test_pass_cli", "test_docs", "test_build_manifest",
                       "test_naming", "test_identity", "test_modules"],
            "checkout": ["test_macos", "test_release"],
            "uppercase": ["test_target_c", "test_dual_names"],
            "rehearsal": ["test_history_replay", "test_discovery_replay", "test_rehearsal_roots"],
        }.items():
            self.assertTrue(set(required) <= {c.split(".")[0] for c in groups[category]})
