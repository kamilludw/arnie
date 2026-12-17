"""Check real module reuse, invalidation and safe publication in the default compiler."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

COMPILER = Path('build/arnie').resolve()
MAIN = """I HAVE DETAILED FILES deep.lib

IT'S SHOWTIME
    TALK TO THE HAND lib.number()
"""
API = """## Return a number.
TURN IT ON LEARN IT WELL number() int
    TAKE IT BACK value()
"""
BODY = """LEARN IT WELL value() int
    TAKE IT BACK 42
"""


class ModuleCache(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.cache = self.root / "body cache"
        self.src = self.root / "main.arn"
        self.src.write_text(MAIN)
        self.dep = self.root / "deep/lib"
        self.dep.mkdir(parents=True)
        self.api = self.dep / "api.arn"
        self.api.write_text(API)
        self.body = self.dep / "value.arn"
        self.body.write_text(BODY)

    def cli(self, *args, status=0):
        p = subprocess.run([COMPILER, *args], cwd=self.root, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, (args, p.stderr))
        self.assertFalse(p.stdout if status else p.stderr)
        return p.stdout if not status else p.stderr

    def explain(self, root, dep):
        self.assertEqual(self.cli('explain', '.', '--cache', self.cache),
                         f'{root} root\n{dep} deep/lib\n'.encode())

    def build(self, answer, mode='--cache'):
        self.assertEqual(self.cli("build", ".", "-o", "app", mode, self.cache), b"")
        self.assertEqual(subprocess.check_output([self.root / "app"]), answer + b"\n")
        self.explain('hit', 'hit')

    def entries(self):
        return {p: (p.stat().st_ino, p.read_bytes()) for p in self.cache.glob("*.body")}

    def test_reuse(self):
        self.explain('miss', 'miss')
        self.assertFalse(self.cache.exists())
        self.build(b'42')
        cold = self.entries()
        self.assertEqual(len(cold), 2)
        self.build(b'42')
        self.assertEqual(self.entries(), cold)
        self.body.write_text(BODY.replace("42", "73"))
        self.explain('hit', 'miss')
        self.build(b'73')
        self.assertEqual(len(self.entries()), 3)
        self.api.write_text(API.replace("number() int", "number() bool").replace(
            "BACK value()", "BACK value() == 73"))
        self.explain('miss', 'miss')
        self.build(b'AFFIRMATIVE')
        self.assertEqual(len(self.entries()), 5)

    def test_repair_and_rebuild(self):
        self.build(b'42')
        cold = self.entries()
        for change in [lambda data: b'partial', lambda data: data + b'extra',
                       lambda data: data[:-1] + bytes([data[-1] ^ 1])]:
            for p, (_, data) in cold.items():
                p.write_bytes(change(data))
            self.explain('miss', 'miss')
            self.build(b'42')
            for p, (_, data) in cold.items():
                self.assertEqual(p.read_bytes(), data)
        before = self.entries()
        for p in before:
            os.link(p, self.root / p.name)
        self.build(b'42', '--rebuild')
        for p, (inode, data) in before.items():
            self.assertNotEqual(p.stat().st_ino, inode)
            self.assertEqual(p.read_bytes(), data)

    def test_invalid_body_and_options(self):
        self.build(b'42')
        before = self.entries()
        self.body.write_text(BODY.replace("42", "NEGATIVE"))
        self.explain('hit', 'miss')
        self.assertIn(b'E022', self.cli('build', '.', '-o', 'app', '--cache', self.cache, status=1))
        self.assertEqual(before, self.entries())
        self.assertEqual(subprocess.check_output([self.root / "app"]), b'42\n')
        self.assertFalse(list(self.cache.glob('pending-*')))
        for args in [('explain', '.'), ('explain', '.', '--rebuild', 'dir'),
                     ('build', '.', '--cache', ''), ('build', '.', '--cache'),
                     ('build', '.', '--cache', 'd', '--rebuild', 'd')]:
            self.cli(*args, status=2)

    def test_default_destination(self):
        self.cli('build', self.src, '--cache', self.cache)
        self.assertEqual(subprocess.check_output([self.root / 'a.out']), b'42\n')
        self.explain('hit', 'hit')
