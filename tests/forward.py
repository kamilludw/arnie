"""Whole return lists through native calls, effects and cleanup."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
pair = """LEARN IT WELL PAIR() (int, bool)
    TAKE IT BACK 42, AFFIRMATIVE

"""
entry = """IT'S SHOWTIME
    TALK TO THE HAND 1
"""
fallible = """WHAT THE HELL ARE YOU PROBLEM
    MISSING(string)

DO IT LEARN IT WELL FETCH(S: string, OK: bool) (string, int, PROBLEM?)
    TALK TO THE HAND S
    WHAT IF THIS IS A DREAM OK
        TAKE IT BACK S, 42, NO CHANCE
    TAKE IT BACK S, 0, PROBLEM.MISSING(S)

DO IT LEARN IT WELL FORWARD(OK: bool) (string, int, PROBLEM?)
    STAY HERE PREFIX = string.concat("a", "b")
    TAKE IT BACK (FETCH(string.concat(PREFIX, "!"), OK))

"""
bound = """IT'S SHOWTIME
    STAY HERE DATA, N, ERR = FORWARD(AFFIRMATIVE)
"""


class Forward(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "main.arn"

    def command(self, *args, status=0):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, status, result)
        if status == 0:
            self.assertEqual(result.stderr, "")
        return result

    def reject(self, program, code):
        self.source.write_text(program)
        result = self.command(compiler, "check", "main.arn", "--json", status=1)
        error = json.loads(result.stderr)
        self.assertEqual(error["code"], code, error)
        return program[error["start"]:error["end"]]

    def sanitized(self, program, output, status=0):
        self.source.write_text(program)
        generated = self.command(compiler, "emit-c", "main.arn").stdout
        (self.root / "main.c").write_text(generated)
        self.command("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                     "-fno-sanitize-recover=all", "main.c", "-o", "main")
        result = subprocess.run(["./main"], cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout), (status, output), result)
        self.assertRegex(result.stderr, r"^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 [^\n]+\n$")

    def test_success_failure_and_discard(self):
        self.sanitized(fallible + bound + """    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND DATA
        TALK TO THE HAND N
    STAY HERE _, _, FAILURE = FORWARD(NEGATIVE)
    WHAT IF THIS IS A DREAM FAILURE != NO CHANCE
        TALK TO THE HAND FAILURE == PROBLEM.MISSING("ab!")
    STAY HERE _, _, _ = FORWARD(NEGATIVE)
""", "ab!\nab!\n42\nab!\nAFFIRMATIVE\nab!\n")

    def test_guard(self):
        for body, code in [
            (bound + "    TALK TO THE HAND DATA\n", "E010"),
            (bound.replace("DATA, N, ERR", "DATA, _, _"), "E020"),
            (bound.replace("DATA, N", "_, _"), "E020"),
            (bound + "    WHAT IF THIS IS A DREAM ERR != NO CHANCE\n        TALK TO THE HAND N\n", "E010"),
        ]:
            with self.subTest(body=body):
                self.reject(fallible + body, code)

    def test_whole_signature(self):
        for signature, expression, code in [
            ("int", "PAIR()", "E021"),
            ("(int, bool, int)", "PAIR()", "E021"),
            ("(bool, int)", "PAIR()", "E022"),
            ("(int, bool?)", "PAIR()", "E022"),
            ("(int, bool)", "PAIR(), AFFIRMATIVE", "E021"),
            ("(int, bool)", "PAIR() + 1", "E021"),
            ("(int, bool)", "1, PAIR()", "E021"),
            ("(int, bool)", "PAIR(1)", "E021"),
            ("(int, bool)", "(PAIR()", "E003"),
            ("(int, bool)", "pair()", "E004"),
        ]:
            with self.subTest(expression=expression, signature=signature):
                source = pair + f"LEARN IT WELL WRAP() {signature}\n    TAKE IT BACK {expression}\n\n" + entry
                self.reject(source, code)
        self.reject(fallible.replace("DO IT LEARN IT WELL FORWARD", "LEARN IT WELL FORWARD") + entry, "E018")
        self.reject(fallible.replace("int, PROBLEM?)\n    STAY", "int, string?)\n    STAY") + entry, "E022")

    def test_order_and_self_tail_call(self):
        self.source.write_text("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL COUNT(N: int, A: int, B: int) (int, int)
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK A, B
    TAKE IT BACK (COUNT(N - 1, B, A))

DO IT LEARN IT WELL WRAP() (int, int)
    TAKE IT BACK COUNT(100001, MARK(1), MARK(2))

IT'S SHOWTIME
    STAY HERE A, B = WRAP()
    TALK TO THE HAND A
    TALK TO THE HAND B
""")
        self.assertEqual(self.command(compiler, "run", "main.arn").stdout, "1\n2\n2\n1\n")

    def test_unrelated_error(self):
        source = fallible.replace('    STAY HERE PREFIX', '    STAY HERE _, E = ioRead("sample")\n    STAY HERE PREFIX')
        self.assertEqual(self.reject(source + entry, "E020"), "E")

    def test_io(self):
        (self.root / "sample").write_bytes(b"abc")
        self.sanitized("""DO IT LEARN IT WELL LOAD(PATH: string) (bytes, IoError?)
    TAKE IT BACK ioRead(PATH)

IT'S SHOWTIME
    STAY HERE DATA, ERR = LOAD("sample")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
    STAY HERE _, FAIL = LOAD("missing")
    WHAT IF THIS IS A DREAM FAIL != NO CHANCE
        TALK TO THE HAND FAIL == IoError.Open
""", "3\nAFFIRMATIVE\n")

    def test_handle_warning(self):
        self.source.write_text("""DO IT LEARN IT WELL OPEN() (int, IoError?)
    TAKE IT BACK ioReader("main.arn")

IT'S SHOWTIME
    STAY HERE H, ERR = OPEN()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE CLOSE = ioClose(H)
        WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
            TALK TO THE HAND CLOSE == IoError.Argument
""")
        self.assertIn("main.arn:2:18: V004:", self.command(compiler, "vet", "main.arn").stdout)
        self.assertEqual(self.command(compiler, "run", "main.arn").stdout, "AFFIRMATIVE\n")

    def test_reader(self):
        self.source.write_text("""LEARN IT WELL DECODE(B: bytes) (int?, int)
    TAKE IT BACK bytes.readVarint(B, 0)

IT'S SHOWTIME
    STAY HERE VALUE, WIDTH = DECODE(bytes.writeVarint(-65))
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE
        TALK TO THE HAND WIDTH
""")
        self.assertEqual(self.command(compiler, "run", "main.arn").stdout, "-65\n2\n")

    def test_import_and_format(self):
        library = self.root / "LIB"
        library.mkdir()
        (library / "pair.arn").write_text("## Get a pair.\nTURN IT ON " + pair.rstrip() + "\n")
        source = """I HAVE DETAILED FILES LIB

LEARN IT WELL GET() (int, bool)
    TAKE IT BACK LIB.PAIR()  # both

IT'S SHOWTIME
    STAY HERE N, OK = GET()
    WHAT IF THIS IS A DREAM OK
        TALK TO THE HAND N
"""
        self.source.write_text(source.replace("int, bool", "int,bool"))
        for _ in range(2):
            self.command(compiler, "fmt", "main.arn")
            self.assertEqual(self.source.read_text(), source)
        self.assertEqual(self.command(compiler, "run", "main.arn").stdout, "42\n")

    def test_exit(self):
        self.sanitized("""DO IT LEARN IT WELL STOP(S: string) (string, bool)
    TALK TO THE HAND S
    HASTA LA VISTA, BABY 27

DO IT LEARN IT WELL SEND() (string, bool)
    TAKE IT BACK STOP(string.concat("a", "b"))

IT'S SHOWTIME
    STAY HERE _, _ = SEND()
    TALK TO THE HAND 0
""", "ab\n", 27)


if __name__ == "__main__":
    unittest.main()
