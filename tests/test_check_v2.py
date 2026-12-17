"""Independent project diagnostics must identify the original UTF-8 bytes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class ProjectDiagnostics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name, 'é "file".arn')

    def check(self, binary="arnie"):
        result = subprocess.run(["build/" + binary, "check", self.source, "--json"],
                                capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout), (1, b""), result)
        return result.stderr

    def test_undeclared(self):
        for expr in ["driverMark(", "driverMark(NEGATIVE)", "driverMark()", "unknown",
                     "anotherCall(1)", "unresolved("]:
            with self.subTest(expr=expr):
                self.source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + expr + "\n")
                self.assertEqual(self.check(), self.check("mixed"))

    def test_reference_after_multibyte_text(self):
        raw = ('LEARN IT WELL f(first: string, second: int) int\r\n'
               '    TALK TO THE HAND first\r\n'
               '    TAKE IT BACK second\r\n'
               "IT'S SHOWTIME\r\n"
               '    TALK TO THE HAND f("🌍", (NEGATIVE))\r\n').encode()
        raw = b"DO IT " + raw
        self.source.write_bytes(raw)
        d = json.loads(self.check())
        self.assertEqual((d["version"], d["file"], d["line"]), (2, str(self.source), 5))
        self.assertEqual((d["expected"], d["received"]), ("int", "bool"))
        self.assertEqual(raw[d["start"]:d["end"]], b"(NEGATIVE)")
        related, = d["related"]
        self.assertEqual(raw[related["start"]:related["end"]], b"second")

    def test_parameter_in_another_file(self):
        dependency = self.source.parent / "items"
        dependency.mkdir()
        target = dependency / "helper.arn"
        raw = ("## Identity.\r\nTURN IT ON LEARN IT WELL identity(number: int) int\r\n"
               "    TAKE IT BACK number\r\n").encode()
        target.write_bytes(raw)
        self.source.write_text("I HAVE DETAILED FILES items\nIT'S SHOWTIME\n"
                               "    TALK TO THE HAND items.identity(NEGATIVE)\n")
        related, = json.loads(self.check())["related"]
        self.assertEqual(Path(related["file"]), target)
        self.assertEqual((related["line"], related["start"]), (2, raw.index(b"number")))
        self.assertEqual(raw[related["start"]:related["end"]], b"number")

    def test_malformed_expression_endpoints(self):
        for expr in ["1 +", '"oops', "2 / 0", '"🌍 {1+}"', '"{1 #}"',
                     '"{}"', '"bad }"', r'"bad \q"', '"missing {1+2"']:
            with self.subTest(expr=expr):
                text = "IT'S SHOWTIME\r\n    TALK TO THE HAND " + expr + "\r\n"
                self.source.write_bytes(text.encode())
                self.assertEqual(self.check(), self.check("mixed"))

    def test_nested_scan_error(self):
        expr = '"é {string.concat("x", "🌏 {@}")}"'
        raw = ("IT'S SHOWTIME\r\n    TALK TO THE HAND " + expr + "\r\n").encode()
        self.source.write_bytes(raw)
        d = json.loads(self.check())
        self.assertEqual((d["version"], d["line"], d["start"]), (2, 2, raw.index(b"@")))

    def test_indentation_column(self):
        for prefix in ["  ", "      ", "\t", "  \t"]:
            with self.subTest(prefix=prefix):
                self.source.write_bytes(b"IT'S SHOWTIME\r\n" + prefix.encode() + b"TALK TO THE HAND 42")
                self.assertEqual(self.check(), self.check("mixed"))
