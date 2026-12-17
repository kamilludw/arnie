"""Preserve original source positions and diagnostic precedence in the default."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class CoreDiagnostics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "é.arn"

    def reject(self, code, body):
        self.path.write_bytes(b"IT'S SHOWTIME\r\n    " + body + b"\r\n")
        def diagnostic(binary):
            p = subprocess.run(["build/" + binary, "check", self.path, "--json"],
                               capture_output=True, timeout=20)
            self.assertEqual((p.returncode, p.stdout), (1, b""), p)
            return json.loads(p.stderr)
        reference = diagnostic("mixed")
        self.assertEqual(reference["code"], code)
        self.assertEqual(diagnostic("arnie"), reference)

    def test_reservations(self):
        for word in "int float bool string bytes void self for in".split():
            for target in ["STAY HERE ", "LIQUID METAL x, "]:
                with self.subTest(word=word, target=target):
                    self.reject("E004", (target + word + " = 4").encode())

    def test_target_spelling(self):
        for word in ["Number", "AFFIRMATIVE", "_x", "ab_cd", "b"*64]:
            with self.subTest(word=word):
                self.reject("E004", ("STAY HERE " + word + " = 1").encode())

    def test_valid_boundaries(self):
        for name in ["integer", "forEach", "in2", "b"*63]:
            with self.subTest(name=name):
                self.path.write_text("IT'S SHOWTIME\n    STAY HERE _ = 1\n"
                                     f"    STAY HERE {name} = 42\n    TALK TO THE HAND {name}\n")
                self.assertEqual(subprocess.check_output(["build/arnie", "run", self.path]), b"42\n")

    def test_expressions(self):
        for code, expression in [
            ("E003", "1 extra"), ("E005", "(1"), ("E005", "(1   "),
            ("E005", "[1, 2"), ("E005", "(1]"), ("E003", "1)"),
            ("E011", "9223372036854775807 + 1"), ("E011", "9223372036854775808"),
            ("E011", "-9223372036854775808 / -1"), ("E011", "-9223372036854775809"),
        ]:
            with self.subTest(expression=expression):
                self.reject(code, ("TALK TO THE HAND " + expression).encode())

    def test_unclosed_expressions(self):
        for expression in ['"🌏 {(1}"', '"[{[1}"', '(1 + [1', '[1, (2', '(1 +']:
            with self.subTest(expression=expression):
                self.reject("E004" if expression.endswith("+") else "E005",
                            ("TALK TO THE HAND " + expression).encode())

    def test_source_lines(self):
        for bad in [b"\xff", b"\x00", b"x"*65536]:
            with self.subTest(byte=bad[:1]):
                self.reject("E001", b'# valid \xc3\xa9\r\n    # ' + bad + b'\r\n    TALK TO THE HAND 42')

    def test_control_flow(self):
        self.reject("E014", b"STAY HERE unused = 1")

    def test_unused_human_details(self):
        self.reject("E014", b"STAY HERE unused = 1")
        p = subprocess.run(["build/arnie", "check", self.path], capture_output=True)
        self.assertEqual((p.returncode, p.stdout), (1, b""))
        self.assertIn(b": E014: unused local\n", p.stderr)
        self.assertIn(b"unused binding unused", p.stderr)

    def test_missing_suite(self):
        for header in [b"REPEAT", b"WHAT IF THIS IS A DREAM AFFIRMATIVE"]:
            with self.subTest(header=header):
                self.reject("E002", header + b"\r\n    TALK TO THE HAND 1")

    def test_suite_eof(self):
        self.reject("E002", b"REPEAT")

    def test_split_suite(self):
        folder = self.path.parent / "tools"
        folder.mkdir()
        (folder / "a.arn").write_text("## Value.\nTURN IT ON LEARN IT WELL value() int\n")
        (folder / "b.arn").write_text("    TAKE IT BACK 42\n")
        self.path.write_text("I HAVE DETAILED FILES tools\nIT'S SHOWTIME\n"
                             "    TALK TO THE HAND tools.value()\n")
        def diagnostic(binary):
            return subprocess.run(["build/" + binary, "check", self.path, "--json"],
                                  capture_output=True, timeout=20).stderr
        self.assertIn(b"b.arn", diagnostic("mixed"))
        self.assertEqual(diagnostic("arnie"), diagnostic("mixed"))

    def test_unreachable(self):
        self.reject("E015", b"REPEAT\r\n        GO ON\r\n        ABORT MISSION")
