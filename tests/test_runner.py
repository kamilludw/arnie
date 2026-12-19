import json
import subprocess
import tempfile
import unittest
from pathlib import Path


class Runner(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / "suite.arn"

    def invoke(self, command, *flags, status=0):
        result = subprocess.run(["build/arnie", "--legacy-names", command, self.file, *flags],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, status, result.stderr)
        if result.stderr:
            self.assertEqual(status, 1)
            self.assertFalse(result.stdout)
            return result.stderr
        return result.stdout

    def test_validation(self):
        for source, code in [
            ('COME OVER AND FIND OUT x\n    NO FEAR AFFIRMATIVE', "E003"),
            ('COME OVER AND FIND OUT "x"\n    NO FEAR 42', "E010"),
            ("IT'S SHOWTIME\n    NO FEAR NEGATIVE", "E003"),
            ("IT'S SHOWTIME\n    TALK TO THE HAND 1", "E003"),
            ('COME OVER AND FIND OUT "a"\n    STAY HERE n = 0\n    NO FEAR n == 0\n'
             'COME OVER AND FIND OUT "b"\n    NO FEAR n == 0', "E007"),
        ]:
            self.file.write_text(source)
            error = json.loads(self.invoke("test", "--json", status=1))
            self.assertEqual(error["code"], code)

    def test_order_and_format(self):
        self.file.write_text(r'''DO IT LEARN IT WELL once() bool
    TALK TO THE HAND "✓\t\""
    TAKE IT BACK AFFIRMATIVE

COME OVER AND FIND OUT "two\nlines"
    NO FEAR once()||once()

IT'S SHOWTIME
    TALK TO THE HAND 3
''')
        self.invoke("fmt")
        self.invoke("fmt", "--check")
        self.assertEqual(self.invoke("run"), "3\n")
        self.assertEqual(self.invoke("test"), 'PASS two\\nlines\n✓\t"\n1 passed, 0 failed\n')
        result = json.loads(self.invoke("test", "--json"))
        self.assertEqual(result["tests"], [
            dict(name="two\nlines", output='✓\t"\n', passed=True)])

    def test_large_capture_and_overflow(self):
        self.file.write_bytes(('COME OVER AND FIND OUT "big"\r\n'
                               '    LIQUID METAL n = 0\r\n'
                               '    REPEAT n < 10000\r\n'
                               '        TALK TO THE HAND "1234567"\r\n'
                               '        n += 1\r\n'
                               '    NO FEAR n + 9223372036854775807 > 0\r\n').encode())
        result = self.invoke("test", "--json", status=1)
        case = json.loads(result)["tests"][0]
        self.assertEqual(case["output"], "1234567\n" * 10000)
        self.assertEqual(case["message"], "integer overflow")
        self.assertEqual(case["line"], 6)
        self.assertEqual(self.file.read_bytes()[case["start"]:case["end"]],
                         b"n + 9223372036854775807")

    def test_byte_bounds_and_binary_capture(self):
        self.file.write_text("""COME OVER AND FIND OUT "index"
    NO FEAR bytes.at(bytes.encode("é"), 2) == 0

COME OVER AND FIND OUT "next"
    STAY HERE s = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM s != NO CHANCE
        TALK TO THE HAND "{s}ok"
    NO FEAR s != NO CHANCE
""")
        result = json.loads(self.invoke("test", "--json", status=1))
        trap, following = result["tests"]
        self.assertFalse(trap["passed"])
        self.assertEqual(trap["message"], "byte range out of bounds")
        self.assertEqual((trap["line"], trap["column"]), (2, 13))
        self.assertEqual(self.file.read_bytes()[trap["start"]:trap["end"]],
                         'bytes.at(bytes.encode("é"), 2)'.encode())
        self.assertEqual(following, dict(name="next", passed=True, output="\0ok\n"))

    def test_trap_range(self):
        for expr in ["1 / n == 1", "10 + (1 / n) == 1"]:
            self.file.write_text('COME OVER AND FIND OUT "trap"\n'
                                 '    LIQUID METAL n = 0\n'
                                 f'    NO FEAR {expr}\n')
            self.invoke("fmt", "--check")
            case = json.loads(self.invoke("test", "--json", status=1))["tests"][0]
            self.assertEqual(self.file.read_bytes()[case["start"]:case["end"]], b"1 / n")

    def test_mixed_benchmarks(self):
        self.file.write_text("""LET'S KICK SOME ICE "bad"
    LIQUID METAL zero = 0
    TAKE IT BACK 1 / zero

COME OVER AND FIND OUT "only test"
    NO FEAR AFFIRMATIVE

LET'S KICK SOME ICE "ok"
    TAKE IT BACK -9223372036854775808
""")
        report = json.loads(self.invoke("bench", "--json", status=1))
        self.assertEqual((report["failed"], report["passed"]), (1, 1))
        bad, good = report["benchmarks"]
        self.assertEqual((bad["name"], good["name"]), ("bad", "ok"))
        self.assertFalse(bad["passed"])
        self.assertEqual(bad["message"], "division by zero")
        self.assertEqual((bad["line"], bad["column"]), (3, 18))
        self.assertEqual(self.file.read_bytes()[bad["start"]:bad["end"]], b"1 / zero")
        self.assertEqual(good["checksum"], -(2**63))
        self.assertEqual(len(good["samples_ns"]), 9)
        self.assertEqual(self.invoke("test"), "PASS only test\n1 passed, 0 failed\n")
