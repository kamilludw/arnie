"""Check immediate termination, effect checking and ownership on both native drivers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()


class ExplicitExit(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "main.arn"

    def command(self, *args, status=0):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, status, result)
        return result

    def native(self, program, code, output="", error=""):
        self.source.write_text(program)
        result = self.command(compiler, "run", "main.arn", status=code)
        self.assertEqual((result.stdout, result.stderr), (output, error))

    def sanitized(self, program, code, output):
        self.source.write_text(program)
        generated = self.command(compiler, "emit-c", "main.arn")
        (self.root / "main.c").write_text(generated.stdout)
        self.command("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                     "-fno-sanitize-recover=all", "main.c", "-o", "main")
        result = self.command("./main", status=code)
        self.assertEqual(result.stdout, output)
        self.assertRegex(result.stderr, r"^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 [^\n]+\n$")

    def test_range(self):
        for value in [0, 255, -1, 256, 2**63-1, -(2**63)]:
            with self.subTest(value=value):
                valid = 0 <= value <= 255
                self.native(f"""IT'S SHOWTIME
    ioStatus(19)
    LIQUID METAL CODE = {value}
    HASTA LA VISTA, BABY CODE
""", value if valid else 1, error="" if valid else "line 4: exit code out of range\n")

    def test_format(self):
        program = """IT'S SHOWTIME
    HASTA LA VISTA, BABY (40 + 2)  # done
"""
        self.source.write_text(program.replace("40 + 2", "40+2"))
        for _ in range(2):
            self.command(compiler, "fmt", "main.arn")
            self.assertEqual(self.source.read_text(), program)
        self.command(compiler, "fmt", "main.arn", "--check")
        self.native(program, 42)

    def test_diagnostics(self):
        entry = "IT'S SHOWTIME\n    "
        end = "HASTA LA VISTA, BABY"
        cases = [
            (entry + end, "E003"),
            (entry + end + ' "1"', "E010"),
            (entry + end + " AFFIRMATIVE", "E010"),
            (entry + end + " 1 2", "E003"),
            (entry + end + " 0\n    TALK TO THE HAND 2", "E015"),
            (entry + "STAY HERE _, ERR = ioArgument(0)\n    " + end + " 1", "E020"),
            ("LEARN IT WELL PURE() int\n    " + end + " 1\n" + entry + "TALK TO THE HAND PURE()", "E018"),
            ("LET'S KICK SOME ICE \"cost\"\n    " + end + " 1", "E018"),
        ]
        for program, code in cases:
            with self.subTest(program=program):
                self.source.write_text(program + "\n")
                result = self.command(compiler, "check", "main.arn", "--json", status=1)
                diagnostic = json.loads(result.stderr)
                self.assertEqual(diagnostic["code"], code)
                if code == "E018":
                    self.assertEqual(program[diagnostic["start"]:diagnostic["end"]], end)

    def test_unwind(self):
        self.sanitized("""DO IT LEARN IT WELL MARK(I: int) int
    TALK TO THE HAND I
    TAKE IT BACK I

DO IT LEARN IT WELL QUIT(S: string) string
    TALK TO THE HAND S
    HASTA LA VISTA, BABY MARK(20) + MARK(3)

IT'S SHOWTIME
    REPEAT ITEM in [string.concat("a", "b")]
        TALK TO THE HAND string.concat(string.concat(ITEM, "!"), QUIT(ITEM))
    TALK TO THE HAND "unreachable at runtime"
""", 23, "ab\n20\n3\n")

    def test_temporary_callback(self):
        self.sanitized("""DO IT LEARN IT WELL STOP(PATH: string) int
    TALK TO THE HAND string.length(PATH) > 0
    HASTA LA VISTA, BABY 7

IT'S SHOWTIME
    STAY HERE _, _, _ = ioWithTempDir(".", STOP)
    TALK TO THE HAND "unexpected"
""", 7, "AFFIRMATIVE\n")
        self.assertEqual(list(self.root.glob(".arnie.*")), [])

    def test_return_and_callbacks(self):
        self.sanitized("""DO IT LEARN IT WELL STOP(X: int) int
    HASTA LA VISTA, BABY X

DO IT LEARN IT WELL AFTER(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

DO IT LEARN IT WELL PAIR(F: DO IT(int) => int) (string, int)
    TAKE IT BACK string.concat("a", "b"), F(13)

IT'S SHOWTIME
    STAY HERE _, _ = PAIR(STOP => AFTER)
    TALK TO THE HAND "unexpected"
""", 13, "")

    def test_http_handler(self):
        self.sanitized(r"""DO IT LEARN IT WELL REPLY(PATH: string, _: int) bytes
    TALK TO THE HAND PATH
    HASTA LA VISTA, BABY 8

IT'S SHOWTIME
    STAY HERE REQUEST = bytes.encode("GET /ok HTTP/1.1\r\nHost: test\r\n\r\n")
    STAY HERE _, _ = ioHttpTest(REQUEST, NEGATIVE, REPLY)
    TALK TO THE HAND "unexpected"
""", 8, "/ok\n")

    def test_log_callbacks(self):
        self.native("""DO IT LEARN IT WELL CLOCK() int
    HASTA LA VISTA, BABY 4

DO IT LEARN IT WELL WRITE(LINE: string) bool
    TALK TO THE HAND LINE
    TAKE IT BACK AFFIRMATIVE

IT'S SHOWTIME
    STAY HERE _ = ioLog("info", "info", CLOCK, WRITE, "hello")
    TALK TO THE HAND "unexpected"
""", 4)

    def test_walk(self):
        (self.root / "files").mkdir()
        for name in ["a", "b"]:
            (self.root / "files" / name).touch()
        self.sanitized("""DO IT LEARN IT WELL STOP(PATH: string, _: string) int
    TALK TO THE HAND PATH
    HASTA LA VISTA, BABY 5

IT'S SHOWTIME
    STAY HERE _, _ = ioWalk("files", 1, 2, STOP)
""", 5, "a\n")

    def test_multipart(self):
        data = Path(__file__).resolve().parents[1] / "examples/network/form.bin"
        (self.root / "form.bin").write_bytes(data.read_bytes())
        self.sanitized("""DO IT LEARN IT WELL STOP(NAME: string, _: string, _: bytes, _: bool) int
    TALK TO THE HAND NAME
    HASTA LA VISTA, BABY 6

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("form.bin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, _ = ioMultipart(R, "demo", 4096, 512, 16384, STOP)
""", 6, "title\n")

    def test_partial_collections(self):
        for expression in ['[string.concat("a", "b"), STOP()]',
                           '{"a": string.concat("a", "b"), "b": STOP()}',
                           '{string.concat("a", "b"), STOP()}']:
            with self.subTest(expression=expression):
                self.sanitized("""DO IT LEARN IT WELL STOP() string
    HASTA LA VISTA, BABY 11

IT'S SHOWTIME
    STAY HERE _ = """ + expression + "\n", 11, "")

    def test_test_case(self):
        self.source.write_text("""COME OVER AND FIND OUT "first"
    HASTA LA VISTA, BABY 0

COME OVER AND FIND OUT "second"
    HASTA LA VISTA, BABY 3
""")
        result = self.command(compiler, "test", "main.arn", "--json", status=1)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual((report["passed"], report["failed"]), (1, 1))
        self.assertIn("explicit exit", result.stdout)


if __name__ == "__main__":
    unittest.main()
