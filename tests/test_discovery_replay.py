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

    def test_assembled_discovery(self):
        import re
        import unittest
        from discovery_replay import cases
        roots = [Path(name) for name in ("src", "seed", "docs", "examples", "tests")]
        before = [snapshot(root) for root in roots]
        # A parent unittest -k filter must never narrow the expected inventory.
        ids = {test.id() for test in cases(unittest.TestLoader().discover("tests", "test_*.py"))}
        cmd = [sys.executable, "-B", "tools/rehearse.py", "--assembled-discovery",
               "--choices", "tools/guide-choices.json"]
        result = subprocess.run(cmd, capture_output=True, timeout=1000)
        self.assertEqual(before, [snapshot(root) for root in roots])
        self.assertEqual(result.returncode, 0, result.stderr[-2500:])
        report = json.loads(result.stdout)
        stage = report["assembly"]
        headings = re.findall(r"^#+ .*", Path("docs/spec.md").read_text(), re.M)
        self.assertEqual(stage["specification"]["headings"],
                         [h.replace("Proposed naming migration", "Identifier spelling and migration")
                          for h in headings])
        self.assertGreater(stage["specification"]["bytes"], 0.97 * Path("docs/spec.md").stat().st_size)
        self.assertEqual(stage["specification"]["identifier"], "[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")
        self.assertEqual(stage["specification"]["limit"], 63)
        self.assertEqual(stage["guide"]["uppercase_runs"], 87)
        self.assertEqual(stage["examples"]["legacy_runs"], 109)
        self.assertEqual(stage["discovery"]["groups"], report["groups"])
        self.assertEqual(ids, {name for group in report["groups"].values() for name in group})
        actual = stage["discovery"]["passed"]
        self.assertTrue(set(report["groups"]["legacy"]) <= set(report["passed"]))
        self.assertTrue(set(report["groups"]["uppercase"]) <= set(report["passed"]))
        self.assertGreaterEqual(len(actual), 25)
        self.assertTrue({name for name in ids if name.startswith("test_docs.")} <= set(actual))
        self.assertTrue({name for name in ids if name.startswith("test_roadmap.")} <= set(actual))
        outer = set(report["outer"])
        self.assertIn(self.id(), outer)
        self.assertTrue(outer <= set(report["groups"]["rehearsal"]))
        self.assertEqual(ids - outer, set(actual + report["passed"]))
        self.assertFalse(outer & set(actual + report["passed"]))
        nested = subprocess.run(cmd, env=dict(os.environ, ARNIE_DISCOVERY_REPLAY="1", PATH=""),
                                capture_output=True, timeout=10)
        self.assertEqual(nested.returncode, 2)
        self.assertIn(b"nested rehearsal", nested.stderr)
