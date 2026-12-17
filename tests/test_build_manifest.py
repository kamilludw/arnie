"""Exercise the independent manifest against real C, binaries and source updates."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


COMPILER = Path("build/arnie").resolve()


class BuildManifest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="manifest graph ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree("examples/maths", self.root / "maths")
        self.entry = self.root / 'entry "é".arn'
        shutil.copy("examples/modules.arn", self.entry)
        self.app = self.root / "native app"
        self.report = self.root / "saved report.json"

    def cli(self, *args, status=0, stats=None):
        p = subprocess.run([COMPILER, *args], cwd=self.root, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, (args, p.stderr))
        if status:
            self.assertFalse(p.stdout)
            return p.stderr
        self.assertEqual(p.stderr, b"" if stats is None else ('{"peak_jobs":%d}\n' % stats).encode())
        return p.stdout

    def build(self, *args, **kw):
        return self.cli("build", self.root, "-o", self.app, *args, **kw)

    def test_artifacts_across_cache_and_workers(self):
        data = self.build("--rebuild", "objects", "--jobs", "4", "--stats", "--manifest", stats=2)
        self.report.write_bytes(data)
        report = json.loads(data)
        self.assertEqual(data, (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode())
        self.assertEqual(report["schema"], 1)
        self.assertNotIn(str(self.root).encode(), data)
        sources = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in self.root.rglob("*.arn")}
        self.assertEqual(report["inputs"], sources)
        self.assertEqual(report["artifacts"], {
            "c": hashlib.sha256(self.cli("emit-c", self.entry)).hexdigest(),
            "executable": hashlib.sha256(self.app.read_bytes()).hexdigest()})
        self.assertEqual(subprocess.check_output([self.app]), b"42\n")
        original = self.app.stat()
        self.assertEqual(self.build("--cache", "objects", "--jobs", "2", "--stats",
                                    "--verify-manifest", self.report, stats=0), b"")
        self.assertEqual(self.build("--verify-manifest", self.report), b"")
        self.assertEqual(self.app.stat().st_mtime_ns, original.st_mtime_ns)
        self.assertEqual(self.app.stat().st_ino, original.st_ino)

    def test_verification_neither_links_nor_executes(self):
        data = self.build("--manifest")
        self.report.write_bytes(data)
        replacement = b"#!/bin/sh\ntouch executed\n"
        self.app.write_bytes(replacement)
        self.assertEqual(self.build("--verify-manifest", self.report, status=1),
                         b"manifest mismatch: artifacts\n")
        self.assertEqual(self.app.read_bytes(), replacement)
        self.assertFalse((self.root / "executed").exists())
        self.app.unlink()
        self.assertIn(b"manifest:", self.build("--verify-manifest", self.report, status=2))
        self.assertFalse(self.app.exists())

    def test_invalid_reports_and_stale_inputs(self):
        data = self.build("--manifest")
        self.report.write_bytes(b"{")
        self.assertIn(b"manifest:", self.build("--verify-manifest", self.report, status=2))
        self.report.write_bytes(data.rstrip())
        self.assertEqual(self.build("--verify-manifest", self.report, status=1),
                         b"manifest mismatch: format\n")
        self.report.write_bytes(data)
        self.entry.write_text(self.entry.read_text() + "# comment\n")
        self.assertEqual(self.build("--verify-manifest", self.report, status=1),
                         b"manifest mismatch: inputs\n")
        self.entry.write_text("IT'S SHOWTIME\n    TALK TO THE HAND missing\n")
        for flags in [("--manifest",), ("--verify-manifest", self.report)]:
            self.assertIn(b"E007", self.build(*flags, status=1))

    def test_flag_operands(self):
        report = self.cli("build", self.entry, "-o", "--verify-manifest",
                          "--cache", "--manifest", "--manifest")
        self.assertTrue((self.root / "--manifest").is_dir())
        (self.root / "--jobs").write_bytes(report)
        self.assertEqual(self.cli("build", self.entry, "-o", "--verify-manifest",
                                  "--verify-manifest", "--jobs"), b"")
        for flags in [("--manifest", "--manifest"), ("--manifest", "--jobs", "1"),
                      ("--verify-manifest", ""), ("--verify-manifest",),
                      ("--verify-manifest", "file", "--manifest")]:
            self.build(*flags, status=2)
        self.cli("emit-c", self.entry, "--manifest", status=2)
