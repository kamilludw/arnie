"""Historical replay must be exhaustive and fail on a new failing script."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from history_replay import replay
from rehearsal import snapshot


class HistoryReplay(unittest.TestCase):
    def test_failed_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            (tree / "Makefile").write_text("")
            scripts = tree / "tests/milestones"
            scripts.mkdir(parents=True)
            (scripts / "0.0.1.sh").write_text("exit 37\n")
            with self.assertRaisesRegex(ValueError, r"0\.0\.1\.sh.*37"):
                replay(tree)

    def test_all(self):
        roots = [Path(name) for name in ("src", "seed", "examples", "tests/milestones")]
        before = [snapshot(root) for root in roots]
        scripts = {str(s): hashlib.sha256(s.read_bytes()).hexdigest()
                   for s in roots[-1].glob("*.sh")}
        self.assertGreaterEqual(len(scripts), 62)
        result = subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--history"],
                                capture_output=True, timeout=480)
        self.assertEqual(before, [snapshot(root) for root in roots])
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        data = json.loads(result.stdout)
        commands = data["make_test"]
        self.assertIn("python3 tests/seed.py", commands)
        self.assertIn("python3 tests/independent.py build/mixed build/independent", commands)
        self.assertIn("python3 tests/independent.py build/arnie build/independent", commands)
        self.assertIn("sh tests/check.sh", commands)
        self.assertIn("python3 tests/map_cycles.py build/arnie --small", commands)
        self.assertIn("build/arnie fmt src/scanner.arn --check", commands)
        self.assertEqual(commands[-1], "sh tests/storage.sh")
        self.assertFalse(any("unittest discover" in cmd for cmd in commands))
        self.assertEqual(data["grammar"], "legacy")
        self.assertEqual(data["default"], "uppercase")
        self.assertEqual(data["single_grammar"], ["bootstrap", "independent", "scanner"])
        self.assertEqual(scripts, {name: item["sha256"] for name, item in data["milestones"].items()})
        self.assertEqual(data["milestones"]["tests/milestones/0.23.15.sh"]["compiler"],
                         "build/independent")
        self.assertEqual(data["milestones"]["tests/milestones/0.24.0.sh"]["compiler"],
                         "build/arnie")
