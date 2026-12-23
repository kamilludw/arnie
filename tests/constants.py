"""Native named constants, shared by the bootstrap and mixed driver."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
keyword = "JUDGMENT DAY IS INEVITABLE "
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "


class Constants(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "main.arn"

    def command(self, *args, status=0):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, status, result)
        if not status:
            self.assertEqual(result.stderr, "")
        return result

    def reject(self, program, code):
        self.source.write_text(program)
        result = self.command(compiler, "check", "main.arn", "--json", status=1)
        self.assertEqual(result.stdout, "")
        error = json.loads(result.stderr)
        self.assertEqual(error["code"], code, error)
        return program[error["start"]:error["end"]]

    def test_values(self):
        program = """JUDGMENT DAY IS INEVITABLE ANSWER = (BASE + 1) * 2  # forward

JUDGMENT DAY IS INEVITABLE BASE = 20

JUDGMENT DAY IS INEVITABLE LOW = -9223372036854775808

JUDGMENT DAY IS INEVITABLE HIGH = 9223372036854775807

JUDGMENT DAY IS INEVITABLE VALID = !NEGATIVE && LOW < HIGH && (ANSWER == 42 || NEGATIVE)

LEARN IT WELL RESULT() int
    TAKE IT BACK ANSWER

IT'S SHOWTIME
    TALK TO THE HAND "{RESULT()} {VALID} {LOW} {HIGH} {-ANSWER / 5} {-ANSWER % 5}"
"""
        self.source.write_text(program.replace("BASE + 1", "BASE+1"))
        for _ in range(2):
            self.command(compiler, "fmt", "main.arn")
            self.assertEqual(self.source.read_text(), program)
        self.command(compiler, "fmt", "main.arn", "--check")
        result = self.command(compiler, "run", "main.arn")
        self.assertEqual(result.stdout, "42 AFFIRMATIVE -9223372036854775808 9223372036854775807 -8 -2\n")
        generated = self.command(compiler, "emit-c", "main.arn").stdout
        self.assertIn(" = 42LL;", generated)
        self.assertNotIn(" = 20LL;", generated)

    def test_invalid(self):
        cases = [
            ("X 1", "E003"), ("bad = 1", "E004"), ("X = X", "E009"),
            ("X = MISSING", "E007"), ("X = 1 + AFFIRMATIVE", "E010"),
            ("X = NEGATIVE && 2", "E010"), ("X = 1.0", "E010"), ('X = "x"', "E010"),
            ("X = 1 / 0", "E012"), ("X = 9223372036854775807 + 1", "E011"),
            ("X = -9223372036854775808 % -1", "E011"), ("X = 1 < 2 < 3", "E010"),
            ("X = 1\n" + keyword + "X = 2", "E009"),
            ("X = 1\nLEARN IT WELL X() int\n    TAKE IT BACK 1", "E009"),
            ("X = 1\nLEARN IT WELL F(X: int) int\n    TAKE IT BACK X", "E009"),
            ("X = 1\nWHAT'S IN THIS X\n    Y: int", "E009"),
            ("X = F()\nLEARN IT WELL F() int\n    TAKE IT BACK 1", "E010"),
            ("X = F()\nDO IT LEARN IT WELL F() int\n    TALK TO THE HAND 1\n    TAKE IT BACK 1", "E010"),
        ]
        for body, code in cases:
            with self.subTest(body=body):
                self.reject(keyword + body + "\n" + entry + "1\n", code)
        cycle = keyword + "X = Y\n" + keyword + "Y = (\n    X)\n"
        self.assertEqual(self.reject(cycle + entry + "1\n", "E009"), "X")

    def test_scope(self):
        for statement, code in [("X = 0", "E013"), ("X += 1", "E013"), ("STAY HERE X = 1", "E009")]:
            with self.subTest(statement=statement):
                program = keyword + "X = 3\nIT'S SHOWTIME\n    " + statement + "\n    TALK TO THE HAND X\n"
                self.assertEqual(self.reject(program, code), "X")
        self.reject("TURN IT ON " + keyword + "X = 3\n" + entry + "X\n", "E003")

    def test_modules(self):
        library = self.root / "LIB"
        library.mkdir()
        (library / "public.arn").write_text("## An answer.\nTURN IT ON " + keyword + "ANSWER = BASE + 2\n")
        private = library / "private.arn"
        header = "I HAVE DETAILED FILES LIB\n"
        self.source.write_text(header + keyword + "TOTAL = LIB.ANSWER + 1\n" + entry + "TOTAL + LIB.ANSWER\n")
        for base in (40, 40, 39):
            private.write_text(keyword + f"BASE = {base}\n")
            self.command(compiler, "build", "main.arn", "-o", "app", "--cache", "cache", "--jobs", "2")
            self.assertEqual(self.command("./app").stdout, f"{2 * base + 5}\n")
        self.assertIn("LIB.ANSWER", self.command(compiler, "doc", "main.arn").stdout)
        self.reject(header + entry + "LIB.BASE\n", "E007")
        self.reject(header + keyword + "X = LIB.BASE\n" + entry + "X\n", "E007")
        self.reject(header + "IT'S SHOWTIME\n    LIB.ANSWER = 0\n", "E013")
        self.reject(header + keyword + "LIB = 0\n" + entry + "LIB\n", "E009")

    def test_names(self):
        for token in ("AFFIRMATIVE", "NEGATIVE", "REPEAT"):
            with self.subTest(token=token):
                self.assertEqual(self.reject(keyword + token + " = 1\n" + entry + "1\n", "E004"), token)
        self.source.write_text(keyword + "UNUSED = 1\n" + entry + "1\n")
        self.command(compiler, "check", "main.arn")

    def test_symbols(self):
        program = keyword + "LOCAL = 1\n## A count.\nTURN IT ON " + keyword + "COUNT = LOCAL + 1\n"
        self.source.write_text(program)
        api = json.loads(self.command(compiler, "describe", "main.arn").stdout)
        self.assertEqual(api["symbols"], [dict(module=".", public=True, name="COUNT", kind="constant", type="int")])
        context = json.loads(self.command(compiler, "context", "main.arn", "--name", "LOCAL").stdout)
        self.assertEqual(context["symbols"], [dict(module=".", public=False, name="LOCAL", kind="constant", type="int")])
        (self.root / "other.arn").write_text(program.replace("LOCAL + 1", "NEGATIVE"))
        report = self.command(compiler, "compat", "main.arn", "other.arn", status=1)
        self.assertEqual(report.stdout, "breaking COUNT type int -> bool\n")

    def test_bounds(self):
        chain = "".join(keyword + f"X{i} = X{i+1} + X{i+1}\n" for i in range(128))
        suffix = keyword + "X128 = 0\n" + entry + "X128\n"
        self.reject(chain + suffix, "E008")
        self.source.write_text(chain.split("\n", 1)[1] + suffix)
        self.command(compiler, "check", "main.arn")


if __name__ == "__main__":
    unittest.main()
