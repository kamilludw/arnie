"""The staged compiler must translate its own uppercase roots without a seed swap."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import unittest

import benchmark_names
from dual_conformance import exercise
from uppercase_cache import check_pair


class TargetSelf(unittest.TestCase):
    def invoke(self, *args, status=0):
        p = subprocess.run(args, capture_output=True, timeout=180)
        self.assertEqual(p.returncode, status, (args, p.stderr[:500]))
        self.assertFalse(p.stdout[:200] if status else p.stderr[:200])
        return p.stderr if status else p.stdout

    def test_uppercase_fixed_point(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest()
                    for base in ("src", "seed") for p in Path(base).rglob("*") if p.is_file()}

        before = snapshot()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "uppercase compiler"
            build = ["python3", "-B", "tools/target.py", "--self-host", "-o", root, "--choices"]
            choices = "tools/target/scanner-names.json"
            self.invoke(*build, choices)
            compiler = root / "arnie"
            scanner, driver = root / "scanner.arn", root / "driver.arn"
            staged = {p: p.read_bytes() for p in root.rglob("*.arn")}
            self.assertIn(b"I HAVE DETAILED FILES SYNTAX", staged[scanner])
            self.assertIn(b"SYNTAX.TARGET_NAMES(", staged[scanner])
            self.assertIn(b"driverMark(", staged[driver])
            self.assertTrue((root / "SYNTAX/names.arn").is_file())
            self.assertEqual(self.invoke(compiler, "--build-info"),
                             b"driver=arnie scanner=arnie checker=arnie emitter=arnie\n")
            for source, check, emit in [(scanner, "check", "emit-c"),
                                        (driver, "check-driver", "driver-c")]:
                self.assertFalse(self.invoke(compiler, check, source))
                self.assertEqual(self.invoke(compiler, emit, source), source.with_suffix(".c").read_bytes())
            for action in ("check", "emit-c"):
                error = self.invoke(compiler, action, driver, status=1)
                self.assertIn(b"E019", error)
            dual = root / "dual"
            self.invoke("python3", "-B", "tools/dual.py", "--choices", choices, "-o", dual)
            check_pair(self, ["build/arnie"], [compiler], peer=[dual, "--names=uppercase"])
            exercise(dual, compiler)
            benchmark_names.exercise(self, 'build/arnie', compiler)
            error = json.loads(self.invoke(compiler, "check", driver, "--json", status=1))
            start = staged[driver].index(b"driverMark")
            self.assertEqual((error["file"], error["start"], error["end"]), (str(driver), start, start + 10))
            self.assertEqual(self.invoke(compiler, "run", "tools/target/read_id.arn"), b"42\n")
            self.assertEqual(self.invoke(compiler, "run", "tools/target/modules"), b"42\n")
            self.assertIn(b"E004", self.invoke(compiler, "check", "examples/naming.arn", status=1))
            baseline = json.loads(self.invoke("build/arnie", "check", scanner, "--json", status=1))
            self.assertEqual((baseline["code"], baseline["message"], baseline["start"], baseline["end"]),
                             ("E003", "invalid module", 22, 28))
            self.assertIn(b"exist", self.invoke(*build, choices, status=2).lower())
            self.assertEqual(staged, {p: p.read_bytes() for p in root.rglob("*.arn")})
        self.assertEqual(before, snapshot())

    def test_reject_original_tree_choices(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "unpublished"
            err = self.invoke("python3", "-B", "tools/target.py", "--self-host", "-o", dest,
                              "--choices", "tools/scanner-names.json", status=2)
            self.assertIn(b"stale", err.lower())
            self.assertFalse(dest.exists())
