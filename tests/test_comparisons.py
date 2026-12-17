"""Run the embedded comparison tools outside the build tree."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Comparisons(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.exe = self.root / "compiler with spaces"
        shutil.copy2("build/arnie", self.exe)
        self.path = self.root / "sample.arn"
        self.valid = b"IT'S SHOWTIME\n    TALK TO THE HAND 42\n"
        self.path.write_bytes(self.valid)

    def invoke(self, *args, status=0):
        p = subprocess.run([self.exe, *args], cwd=self.root, capture_output=True, timeout=60)
        self.assertEqual(p.returncode, status, p.stderr)
        if status == 0:
            self.assertFalse(p.stderr)
        return p

    def test_check_json(self):
        self.assertEqual(self.invoke("check", self.path, "--json").stdout,
                         b'{"version":2,"errors":[]}\n')
        self.path.write_bytes(b"IT'S SHOWTIME\n    TALK TO THE HAND 1 + NEGATIVE\n")
        error = self.invoke("check", self.path, "--json", status=1)
        self.assertFalse(error.stdout)
        self.assertEqual(json.loads(error.stderr)["code"], "E010")

    def test_conformance(self):
        report = self.invoke("conformance")
        self.assertEqual(json.loads(report.stdout), {"cases": 11, "divergences": []})
        self.invoke("conformance", "missing", status=2)

    def test_parity(self):
        self.assertEqual(self.invoke("parity", self.exe, self.path).stdout,
                         b"parity: 1 inputs, 0 differences\n")
        ref = Path("build/bootstrap").resolve()
        report = self.invoke("parity", ref, self.path, status=1)
        self.assertFalse(report.stderr)
        self.assertIn(b"emit-c " + bytes(self.path) + b" stdout differs", report.stdout)
        self.assertEqual(self.path.read_bytes(), self.valid)
        self.invoke("parity", ref, self.root / "missing", status=2)
        self.invoke("parity", ref, status=2)
