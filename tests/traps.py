"""Native programmer errors, including the private test failure channel."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
entry = "IT'S SHOWTIME\n    "


class Traps(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.main = self.root / "main.arn"

    def command(self, *args, status=0):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, status, result)
        return result

    def test_message_once(self):
        self.main.write_text("""DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

IT'S SHOWTIME
    ioStatus(23)
    trap(string.concat(MARK("left"), MARK("right")))
""")
        result = self.command(compiler, "run", "main.arn", status=1)
        self.assertEqual(result.stdout, "left\nright\n")
        self.assertEqual(result.stderr, "main.arn:7:5: trap: leftright\n")

    def test_pure_import(self):
        folder = self.root / "LIB"
        folder.mkdir()
        source = folder / "check.arn"
        source.write_text("""## Require a positive internal count.
TURN IT ON LEARN IT WELL REQUIRE(N: int) int
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK N
    trap("bad count {N}")
""")
        self.main.write_text("""I HAVE DETAILED FILES LIB

LEARN IT WELL WRAP(N: int) int
    TAKE IT BACK LIB.REQUIRE(N) + 1

IT'S SHOWTIME
    TALK TO THE HAND WRAP(1)
    TALK TO THE HAND WRAP(0)
""")
        for name in ("check.arn", 'new"%s.arn'):
            source = source.rename(folder / name)
            self.command(compiler, "build", "main.arn", "-o", "app", "--cache", "cache", "--jobs", "2")
            result = self.command("./app", status=1)
            self.assertEqual(result.stdout, "2\n")
            self.assertEqual(result.stderr, f"./LIB/{name}:5:5: trap: bad count 0\n")

    def test_relocatable(self):
        self.main.write_text(entry + 'trap("root")\n')
        relative = self.command(compiler, "emit-c", "main.arn")
        absolute = self.command(compiler, "emit-c", self.main)
        self.assertEqual(absolute.stdout, relative.stdout)

    def test_diagnostics(self):
        cases = [
            ("trap()", "E021"),
            ('trap("a", "b")', "E021"),
            ("trap(42)", "E010"),
            ("trap(NEGATIVE)", "E010"),
            ('trap("stop")\n    TALK TO THE HAND 1', "E015"),
            ('STAY HERE _, ERR = ioArgument(0)\n    trap("stop")', "E020"),
            ('STAY HERE S, ERR = ioArgument(0)\n    trap(S)', "E010"),
        ]
        for text, code in cases:
            with self.subTest(text=text):
                self.main.write_text(entry + text + "\n")
                result = self.command(compiler, "check", "main.arn", "--json", status=1)
                self.assertEqual(json.loads(result.stderr)["code"], code)

    def test_effect_check(self):
        self.main.write_text("""DO IT LEARN IT WELL LOG() string
    TALK TO THE HAND 1
    TAKE IT BACK "error"

LEARN IT WELL PURE() int
    trap(LOG())

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
        result = self.command(compiler, "check", "main.arn", "--json", status=1)
        self.assertEqual(json.loads(result.stderr)["code"], "E018")

    def test_format_and_bytes(self):
        for message, expected in [("", ""), (r'é%p\0tail', "é%p\0tail")]:
            program = entry + f'trap(string.concat("{message}", ""))  # stop\n'
            self.main.write_text(program.replace('", "', '","'))
            self.command(compiler, "fmt", "main.arn")
            self.command(compiler, "fmt", "main.arn", "--check")
            self.assertEqual(self.main.read_text(), program)
            generated = self.command(compiler, "emit-c", "main.arn")
            (self.root / "main.c").write_text(generated.stdout)
            self.command("cc", "-std=c17", "-fsanitize=address,undefined",
                         "-fno-sanitize-recover=all", "main.c", "-o", "app")
            result = self.command("./app", status=1)
            self.assertEqual(result.stderr, f"main.arn:2:5: trap: {expected}\n")

    def test_legacy_name(self):
        self.main.write_text("""DO IT LEARN IT WELL trap(s: string) void
    TALK TO THE HAND s
    TAKE IT BACK

IT'S SHOWTIME
    trap("ordinary")
""")
        result = self.command(compiler, "--legacy-names", "run", "main.arn")
        self.assertEqual(result.stdout, "ordinary\n")

    def test_isolation(self):
        text = r'''COME OVER AND FIND OUT "bad"
    TALK TO THE HAND 1
    trap("a\0b\n\"")

COME OVER AND FIND OUT "later"
    NO FEAR AFFIRMATIVE
'''
        self.main.write_text(text)
        result = self.command(compiler, "test", "main.arn", "--json", status=1)
        self.assertEqual(result.stderr, "")
        first, second = json.loads(result.stdout)["tests"]
        self.assertEqual(first, dict(name="bad", passed=False, output="1\n",
                                     message='trap: a\0b\n"', line=3, column=5,
                                     start=text.index("trap"), end=text.index("trap")+4))
        self.assertTrue(second["passed"])

    def test_long_message(self):
        self.main.write_text("""COME OVER AND FIND OUT "long"
    LIQUID METAL S = "x"
    REPEAT string.length(S) < 131072
        S = string.concat(S, S)
    trap(S)
""")
        result = self.command(compiler, "test", "main.arn", "--json", status=1)
        self.assertEqual(result.stderr, "")
        first = json.loads(result.stdout)["tests"][0]
        self.assertEqual(first["message"], "trap: " + "x" * 131072)

    def test_imported_report(self):
        folder = self.root / "LIB"
        folder.mkdir()
        (folder / "fail.arn").write_text("""## Fail on purpose.
TURN IT ON LEARN IT WELL BAD() int
    trap("in library")
""")
        self.main.write_text("""I HAVE DETAILED FILES LIB

COME OVER AND FIND OUT "bad"
    NO FEAR LIB.BAD() == 42
""")
        result = self.command(compiler, "test", "main.arn", status=1)
        self.assertEqual(result.stdout, "FAIL bad\n./LIB/fail.arn:3:5: trap: in library\n0 passed, 1 failed\n")
        result = self.command(compiler, "test", "main.arn", "--json", status=1)
        case = json.loads(result.stdout)["tests"][0]
        self.assertEqual((case["line"], case["column"]), (3, 5))

    def test_bench(self):
        self.main.write_text("""LET'S KICK SOME ICE "bad"
    trap("oops")
""")
        result = self.command(compiler, "bench", "main.arn", status=1)
        self.assertIn("main.arn:2:5: trap: oops", result.stdout)

    def test_property(self):
        self.main.write_text('LEARN IT WELL PROP(_: int) bool\n    trap("oops")\n')
        result = self.command(compiler, "test", "main.arn", "--property", "PROP", "--seed", "42", status=1)
        self.assertIn("fixture=PROP(0)\nmain.arn:2:5: trap: oops\n", result.stdout)


if __name__ == "__main__":
    unittest.main()
