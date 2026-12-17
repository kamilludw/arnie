"""Public and explicit runner commands must select only matching root cases."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

COMPILER = Path("build/arnie").resolve()


class CaseIR(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.arn"

    def command(self, command, status):
        p = subprocess.run([COMPILER, command, self.main, "--json"], capture_output=True,
                           cwd=self.root, timeout=20)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertFalse(p.stderr if status == 0 else p.stdout)
        return json.loads(p.stderr if status else p.stdout)

    def test_select(self):
        (self.root / "lib").mkdir()
        (self.root / "lib" / "suite.arn").write_text('''## Answer.
TURN IT ON LEARN IT WELL answer() int
    TAKE IT BACK 42

COME OVER AND FIND OUT "imported"
    NO FEAR NEGATIVE
''')
        self.main.write_text(r'''I HAVE DETAILED FILES lib

COME OVER AND FIND OUT "a\n✓"
    NO FEAR lib.answer() == 42

LET'S KICK SOME ICE "bench"
    TAKE IT BACK lib.answer()

COME OVER AND FIND OUT "b"
    NO FEAR AFFIRMATIVE
''')
        for suffix in ("", "-ir"):
            tests = self.command("test" + suffix, 0)["tests"]
            self.assertEqual([t["name"] for t in tests], ["a\n✓", "b"])
            bench, = self.command("bench" + suffix, 0)["benchmarks"]
            self.assertEqual((bench["name"], bench["checksum"]), ("bench", 42))

    def test_missing_and_invalid(self):
        for cmd in ("test", "bench", "test-ir", "bench-ir"):
            with self.subTest(cmd=cmd):
                self.main.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
                self.assertEqual(self.command(cmd, 1)["code"], "E003")
                self.main.write_text('''LET'S KICK SOME ICE "missing return"
    STAY HERE _ = 1

COME OVER AND FIND OUT "never run"
    NO FEAR AFFIRMATIVE
''')
                self.assertEqual(self.command(cmd, 1)["code"], "E022")

    def test_unsupported_lowering(self):
        source = Path("examples/interfaces.arn").read_text()
        self.main.write_text(source + '\nCOME OVER AND FIND OUT "blocked"\n    NO FEAR AFFIRMATIVE\n')
        for cmd in ("test", "test-ir"):
            with self.subTest(cmd=cmd):
                error = self.command(cmd, 1)
                self.assertIn("unsupported IR declaration", error["message"])
                self.assertEqual(error["start"], source.index("YOU ARE JOHN CONNOR"))

    def test_literal_titles(self):
        for cmd, header, body in (("test", "COME OVER AND FIND OUT", "NO FEAR AFFIRMATIVE"),
                                  ("bench", "LET'S KICK SOME ICE", "TAKE IT BACK 1")):
            with self.subTest(cmd=cmd):
                self.main.write_text(header + ' "x{1}"\n    ' + body + '\n')
                self.assertEqual(self.command(cmd, 1)["code"], "E006")
                self.main.write_text(header + ' "x\\{1\\}"\n    ' + body + '\n')
                key = "tests" if cmd == "test" else "benchmarks"
                self.assertEqual(self.command(cmd, 0)[key][0]["name"], "x{1}")
