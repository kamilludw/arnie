"""Every advertised compiler pass must be executable on the independent host."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PASSES = ("tokens", "parse", "typecheck", "resolve", "check-arnie", "check-driver",
          "ir", "ir-opt", "emit-ir", "scanner-ir", "driver-ir", "driver-project-ir")


class PassCommands(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.compiler = self.root / "compiler"
        shutil.copyfile("build/arnie", self.compiler)
        self.compiler.chmod(0o755)
        self.path = self.root / "sample file.arn"
        self.path.write_text("IT'S SHOWTIME\n    STAY HERE x = 42\n    TALK TO THE HAND x\n")

    def run_cli(self, *args, status=0):
        p = subprocess.run([self.compiler, *args], cwd=self.root, capture_output=True, timeout=15)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertFalse(p.stdout if status else p.stderr)
        return p.stderr if status else p.stdout

    def test_help_and_arity(self):
        usage = self.run_cli(status=2)
        for action in PASSES:
            with self.subTest(action=action):
                self.assertEqual(self.run_cli(action, status=2), usage)
                self.assertEqual(self.run_cli(action, self.path, "--json", status=2), usage)
                self.assertIn((action + " FILE").encode(), usage.split(b" | "))

    def test_real_passes(self):
        for action in PASSES:
            with self.subTest(action=action):
                expected = subprocess.check_output(["build/mixed", action, self.path])
                self.assertEqual(self.run_cli(action, self.path), expected)

    def test_private_driver(self):
        self.path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND driverMark(1)\n")
        self.run_cli("check-driver", self.path)
        for action in ("driver-ir", "driver-project-ir", "driver-c"):
            self.assertIn(b"driverMark(", self.run_cli(action, self.path))
        for action in ("check", "check-arnie", "typecheck", "ir", "ir-opt", "emit-ir",
                       "scanner-ir", "emit-c"):
            with self.subTest(action=action):
                self.assertTrue(self.run_cli(action, self.path, status=1))
