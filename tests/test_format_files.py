"""Check publication and failure handling of the self-hosted formatter."""
from pathlib import Path
import subprocess
import tempfile
import unittest

COMPILER = Path("build/arnie").resolve()
ODD = b"IT'S SHOWTIME\r\n  TALK TO THE HAND 6*7"
EXPECTED = b"IT'S SHOWTIME\n    TALK TO THE HAND 6 * 7\n"


class FormatFiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "odd name.arn"
        self.source.write_bytes(ODD)

    def fmt(self, *args, data=b"", status=0, expected=b""):
        p = subprocess.run([COMPILER, "fmt", *args], input=data, cwd=self.root,
                           capture_output=True, timeout=10)
        self.assertEqual((p.returncode, p.stdout), (status, expected), p.stderr)
        self.assertEqual(bool(p.stderr), bool(status))
        return p.stderr

    def test_stdin(self):
        dash = self.root / "-"
        dash.write_bytes(b"keep")
        self.fmt("--stdout", "-", data=ODD, expected=EXPECTED)
        self.fmt("-", "--stdout", data=EXPECTED, expected=EXPECTED)
        self.assertEqual(dash.read_bytes(), b"keep")

    def test_failure_locations(self):
        for expr in (b"missing", b'"oops', b"1 + AFFIRMATIVE", b"1 +"):
            with self.subTest(expr=expr):
                data = b"IT'S SHOWTIME\n  TALK TO THE HAND " + expr + b"\n"
                error = self.fmt("-", "--stdout", data=data, status=1)
                self.assertRegex(error, rb"^<stdin>:2:[1-9][0-9]*:")
                self.assertNotIn(b"/dev/fd/", error)

    def test_preserve(self):
        self.source.chmod(0o640)
        self.assertIn(b"needs formatting", self.fmt("--check", self.source, status=1))
        self.assertEqual(self.source.read_bytes(), ODD)
        self.fmt(self.source)
        self.assertEqual(self.source.read_bytes(), EXPECTED)
        self.assertEqual(self.source.stat().st_mode & 0o777, 0o640)
        ino = self.source.stat().st_ino
        self.fmt(self.source)
        self.assertEqual(self.source.stat().st_ino, ino)
        self.assertEqual(list(self.root.iterdir()), [self.source])

    def test_no_publication(self):
        link = self.root / "link.arn"
        link.symlink_to(self.source)
        self.fmt(link, status=2)
        self.assertEqual(self.source.read_bytes(), ODD)
        self.assertTrue(link.is_symlink())
        link.unlink()
        for body in (b"GO ON", b"TALK TO THE HAND missing", b'TALK TO THE HAND "oops',
                     b"TALK TO THE HAND 1 + AFFIRMATIVE", b"#\x00"):
            with self.subTest(body=body):
                data = b"IT'S SHOWTIME\n  " + body + b"\n"
                self.source.write_bytes(data)
                for flags in ((), ("--stdout",), ("--check",)):
                    self.fmt(self.source, *flags, status=1)
                    self.assertEqual(self.source.read_bytes(), data)
                self.assertEqual(list(self.root.iterdir()), [self.source])
