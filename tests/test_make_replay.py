"""Replay the unmodified test target and retain actual command operands."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import history_replay


class MakeReplay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tree = Path(tmp.name)
        (self.tree / "build").mkdir()
        for name in ("arnie", "mixed"):
            (self.tree / "build" / name).write_text("original")
        (self.tree / "Makefile").write_text(
            'test:\n\tsh shell.sh "two words"\n\tpython3 sample.py --check\n'
            'verify: test\n\tpython3 -m unittest discover\n')
        (self.tree / "shell.sh").write_text('test "$1" = "two words"\n')
        (self.tree / "sample.py").write_text('import sys\nassert sys.argv[1:] == ["--check"]\n')

    def test_operands(self):
        self.assertEqual(history_replay.make_test(self.tree),
                         ['sh shell.sh "two words"', 'python3 sample.py --check'])

    def test_failures(self):
        for file in ("sample.py", "shell.sh"):
            path = self.tree / file
            data = path.read_bytes()
            path.write_text("raise SystemExit(37)" if file.endswith(".py") else "exit 37")
            with self.assertRaises(subprocess.CalledProcessError):
                history_replay.make_test(self.tree)
            path.write_bytes(data)

    def test_legacy_overwrite(self):
        (self.tree / "shell.sh").write_text("echo changed >build/mixed")
        with self.assertRaisesRegex(ValueError, "launcher"):
            history_replay.make_test(self.tree)

    def test_late_prerequisite(self):
        import os
        launcher = self.tree / "build/mixed"
        os.utime(launcher, (1, 1))
        (self.tree / "build/bootstrap").touch()
        (self.tree / "Makefile").write_text(
            "test: build/mixed\n\ttouch executed\n"
            "build/mixed: build/bootstrap\n\tcp build/bootstrap build/mixed\n")
        with self.assertRaisesRegex(ValueError, "launcher"):
            history_replay.make_test(self.tree)
        self.assertFalse((self.tree / "executed").exists())
        self.assertEqual(launcher.read_text(), "original")

    def test_discovery(self):
        (self.tree / "Makefile").write_text('test:\n\tpython3 -m unittest discover\n')
        with self.assertRaisesRegex(ValueError, "discovery"):
            history_replay.make_test(self.tree)
