"""Cross-file source diagnostics and separate private driver views."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ENTRY = "I HAVE DETAILED FILES maths\n\nIT'S SHOWTIME\n    TALK TO THE HAND maths.twice(21)\n"
API = """## Double it.
TURN IT ON LEARN IT WELL twice(n: int) int
    TAKE IT BACK helper(n)
"""
HELPER = """LEARN IT WELL helper(n: int) int
    TAKE IT BACK n + n
"""


class ProjectDiagnostics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / 'main "é".arn'
        self.main.write_text(ENTRY)
        lib = self.root / "maths"
        lib.mkdir()
        self.api = lib / "a.arn"
        self.api.write_text(API)
        self.helper = lib / "z.arn"
        self.helper.write_text(HELPER)

    def reject(self, action, *args, binary="arnie"):
        p = subprocess.run(["build/" + binary, action, self.main, *args],
                           capture_output=True, timeout=20)
        self.assertEqual((p.returncode, p.stdout[:20]), (1, b""), p.stderr[:500])
        return p.stderr

    def compare(self, code):
        ref = self.reject("check", "--json", binary="mixed")
        self.assertEqual(json.loads(ref)["code"], code)
        self.assertEqual(self.reject("check", "--json"), ref)
        self.assertIn(code.encode(), self.reject("emit-ir"))

    def test_visibility(self):
        for call, code in [("maths.helper(1)", "E007"), ("maths.unknown()", "E019"),
                           ("42", "E014")]:
            with self.subTest(call=call):
                self.main.write_text(ENTRY.replace("maths.twice(21)", call))
                self.compare(code)

    def test_declarations(self):
        for source, code in [(API + HELPER, "E009"), (API.split("\n", 1)[1], "E003"),
                             (API + "IT'S SHOWTIME\n    TALK TO THE HAND 1\n", "E009"),
                             (API + "I HAVE DETAILED FILES maths\n", "E003"),
                             ("I HAVE DETAILED FILES maths\n" + API, "E009"),
                             ("    TALK TO THE HAND 1\n" + API, "E002")]:
            with self.subTest(source=source):
                self.api.write_text(source)
                self.compare(code)

    def test_inspection_diagnostics(self):
        for source, problem in [(API.split("\n", 1)[1], b"documentation"),
                                ("I HAVE DETAILED FILES maths\n" + API, b"cycle")]:
            with self.subTest(problem=problem):
                self.api.write_text(source)
                compact = self.reject("check-arnie")
                self.assertEqual(compact, self.reject("check"))
                self.assertIn(b"at byte", compact)
                self.assertIn(problem, compact)
                self.assertIn(str(self.api).encode(), self.reject("check"))

    def test_missing_dependency(self):
        self.main.write_text(ENTRY.replace("maths", "absent").replace("\n", "\r\n"))
        self.compare("E007")

    def test_private_diagnostics(self):
        entry = "IT'S SHOWTIME\n    TALK TO THE HAND "
        cases = [("driverOpen(1)", "E021"), ("driverMark()", "E021"),
                 ("driverMark(1, 2)", "E021"), ("driverMark(NEGATIVE)", "E010")]
        for expr, code in cases:
            with self.subTest(expr=expr):
                self.main.write_text(entry + expr + "\n")
                human = self.reject("driver-c")
                self.assertEqual(human.splitlines()[0],
                                 self.reject("driver-c", binary="mixed").splitlines()[0])
                self.assertEqual(json.loads(self.reject("driver-ir"))["code"], code)
                self.assertEqual(self.reject("driver-project-ir"), self.reject("check-driver"))
                self.assertIn(b"E019", self.reject("emit-c"))

    def test_effect(self):
        body = "LEARN IT WELL mark(x: int) int\n    TAKE IT BACK driverMark(x)\n\n"
        self.main.write_text(body + "IT'S SHOWTIME\n    TALK TO THE HAND mark(1)\n")
        self.assertEqual(self.reject("driver-c").splitlines()[0],
                         self.reject("driver-c", binary="mixed").splitlines()[0])
