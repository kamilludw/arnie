"""Review a complete source snapshot before invoking any compiler or linker."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from uppercase_cache import check_pair

EXPORT = [sys.executable, "-B", "tools/target.py", "--snapshot", "--choices"]
CHOICES = "tools/target/scanner-names.json"
STAGE = [sys.executable, "-B", "tools/target_c.py"]
REVIEW = Path("tools/target/snapshot.json")


def contents(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        cls.reference = cls.base / "self host"
        subprocess.run([sys.executable, "-B", "tools/target.py", "--self-host",
                        "--choices", CHOICES, "-o", cls.reference], check=True, timeout=180)
        cls.files = {k: v for k, v in contents(cls.reference).items() if k.endswith(".arn")}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.source = self.work / "source tree"
        self.exe = self.work / "new binary"
        self.sentinel = self.work / "tool-called"
        fake = self.work / "bin"
        fake.mkdir()
        for tool in ("make", "cc", "awk", "patch", "arnie"):
            script = fake / tool
            script.write_text('#!/bin/sh\n: > "$CALLED"\nexit 87\n')
            script.chmod(0o755)
        self.env = dict(os.environ, PATH=str(fake), CALLED=str(self.sentinel))

    def command(self, *args, cwd=None, status=0, guard=False):
        r = subprocess.run(args, cwd=cwd, capture_output=True, timeout=180,
                           env=self.env if guard else None)
        self.assertEqual(r.returncode, status, (args, r.stderr[:500]))
        if guard:
            self.assertFalse(self.sentinel.exists(), args)
        if status:
            self.assertFalse(r.stdout)
            self.assertFalse(self.exe.exists())
        return r.stderr if status else r.stdout

    def stage_sources(self):
        for name, data in self.files.items():
            dest = self.source / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(data)

    def stripped(self):
        tree = self.work / "checkout"
        for name in ("Makefile", "VERSION", "docs/keywords.json", "tools/target_c.py",
                     "tools/target_snapshot.py", REVIEW, "tools/target/exact.h",
                     "tools/target/inventory.patch", "src/arnie.c", "src/independent.c",
                     "src/embed.awk", "src/conformance.py", "src/manifest.py", "src/parity.py",
                     *Path("src").glob("*.h"), *Path("tools/target").glob("fallback*")):
            if Path(name).is_file():
                dest = tree / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(name, dest)
        return tree

    def test_reproducible_reviewed_export(self):
        before = [contents(Path(d)) for d in ("src", "seed")]
        self.assertEqual(len(self.files), 12)
        for dest in (self.source, self.work / "second"):
            self.command(*EXPORT, CHOICES, "-o", dest)
            self.assertEqual(contents(dest), self.files)
            self.command(*STAGE, "--verify-snapshot", dest, guard=True)
        review = json.loads(REVIEW.read_bytes())
        self.assertEqual(review["sources"], {k: hashlib.sha256(v).hexdigest() for k,v in self.files.items()})
        self.command(*EXPORT, CHOICES, "-o", self.source, guard=True, status=2)
        self.assertEqual(contents(self.source), self.files)
        self.assertEqual([contents(Path(d)) for d in ("src", "seed")], before)

    def test_stale_choices(self):
        error = self.command(*EXPORT, "tools/scanner-names.json", "-o", self.source, guard=True, status=2)
        self.assertIn(b"choices", error.lower())
        self.assertFalse(self.source.exists())

    def test_reject_changed_inventory_before_make(self):
        self.stage_sources()
        tree = self.stripped()
        for path in ("scanner.arn", "driver.arn", "SYNTAX/resolver.arn"):
            victim = self.source / path
            with self.subTest(name=path):
                victim.unlink()
                for mode in ("missing", "changed", "link"):
                    if mode == "changed":
                        victim.write_bytes(self.files[path] + b"# mutation\n")
                    if mode == "link":
                        victim.unlink()
                        victim.symlink_to(self.reference / path)
                    err = self.command(*STAGE, "--recover-snapshot", self.source, "-o", self.exe,
                                       status=2, guard=True, cwd=tree)
                    self.assertIn(path.encode(), err)
                victim.unlink()
                victim.write_bytes(self.files[path])
        for extra in ("SYNTAX/unreviewed.arn", "arnie", "scanner.c", "snapshot.json"):
            victim = self.source / extra
            victim.write_text("unreviewed")
            self.assertIn(extra.encode(), self.command(*STAGE, "--verify-snapshot", self.source,
                                                        status=2, guard=True, cwd=tree))
            victim.unlink()
        for name in ("VERSION", "src/arnie.c", "tools/target/fallback.patch", REVIEW):
            with self.subTest(stale=str(name)):
                victim = tree / name
                old = victim.read_bytes()
                victim.write_bytes(old + b" ")
                self.assertIn(str(name).encode(), self.command(*STAGE, "--recover-snapshot", self.source,
                                                              "-o", self.exe, cwd=tree, status=2, guard=True))
                victim.write_bytes(old)

    def test_stripped_recovery(self):
        self.stage_sources()
        tree = self.stripped()
        self.assertFalse(list(tree.rglob("*.arn")))
        before = contents(tree)
        self.command(*STAGE, "--verify-snapshot", self.source, cwd=tree, guard=True)
        self.command(*STAGE, "--recover-snapshot", self.source, "-o", self.exe, cwd=tree)
        self.assertEqual(contents(tree), before)
        self.assertEqual(contents(self.source), self.files)
        check_pair(self, ["build/arnie"], [self.exe], peer=[self.reference / "arnie"])
        self.assertEqual(json.loads(self.command(self.exe, "conformance")), {"cases": 12, "divergences": []})
        self.assertEqual(self.command(self.exe, "run", "tools/target/modules"), b"42\n")
        for stem, action in (("driver", "driver-c"), ("scanner", "emit-c")):
            self.assertEqual(self.command(self.exe, action, self.source / (stem + ".arn")),
                             (self.reference / (stem + ".c")).read_bytes())

    def test_export_preflight(self):
        tree = self.stripped()
        for name in json.loads(REVIEW.read_text())["export"]:
            dest = tree / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(name, dest)
        for name in ("src/scanner.arn", "src/driver.arn", "tools/target/driver.patch"):
            path = tree / name
            data = path.read_bytes()
            path.write_bytes(data + b" ")
            err = self.command(*EXPORT, Path(CHOICES).absolute(), "-o", self.source,
                               guard=True, cwd=tree, status=2)
            self.assertIn(name.encode(), err)
            self.assertFalse(self.source.exists())
            path.write_bytes(data)
        extra = tree / "src/syntax/extra.arn"
        extra.write_text("# extra module input\n")
        err = self.command(*EXPORT, Path(CHOICES).absolute(), "-o", self.source,
                           guard=True, cwd=tree, status=2)
        self.assertIn(extra.name.encode(), err)
        self.assertFalse(self.source.exists())

    def test_output_parent_identity(self):
        self.stage_sources()
        alias = self.source.with_name(self.source.name.upper())
        if not alias.exists():
            # Exercise the identical directory on case-sensitive hosts too.
            alias.symlink_to(self.source, target_is_directory=True)
        self.assertTrue(alias.samefile(self.source))
        for parent in (alias, alias / "SYNTAX", self.source / "SYNTAX"):
            with self.subTest(parent=parent):
                output = parent / "out"
                error = self.command(*STAGE, "--recover-snapshot", self.source, "-o", output,
                                     guard=True, status=2)
                self.assertIn(b"outside", error)
                self.assertFalse(output.exists())
        self.assertEqual(contents(self.source), self.files)

    def test_exact_snapshot_entry_case(self):
        self.stage_sources()
        for name in ("scanner.arn", "SYNTAX/names.arn", "SYNTAX"):
            with self.subTest(name=name):
                item = self.source / name
                renamed = item.with_name(item.name.swapcase())
                middle = self.source / "renaming"
                item.rename(middle)
                middle.rename(renamed)
                err = self.command(*STAGE, "--verify-snapshot", self.source, guard=True, status=2)
                self.assertIn(name.encode(), err)
                renamed.rename(middle)
                middle.rename(item)

    def test_missing_output_parent(self):
        self.stage_sources()
        missing = self.work / "missing" / "out"
        self.command(*STAGE, "--recover-snapshot", self.source, "-o", missing, guard=True, status=2)
        self.assertFalse(missing.exists())
