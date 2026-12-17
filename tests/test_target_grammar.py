"""An explicit target checker processes original source bytes in isolation."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

EXAMPLE = """WHAT'S IN THIS USER
    USER_ID: int

LEARN IT WELL READ_ID(ACCOUNT: USER) int
    TAKE IT BACK ACCOUNT.USER_ID

IT'S SHOWTIME
    STAY HERE CURRENT_USER = USER(USER_ID = 42)
    TALK TO THE HAND READ_ID(CURRENT_USER)
"""


class TargetGrammar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name)
        cls.source = cls.root / "unrelated file.arn"
        cls.target = cls.root / "target"
        if Path("tools/target.py").is_file():
            subprocess.run(["python3", "-B", "tools/target.py", "-o", cls.target],
                           check=True, timeout=180)

    def invoke(self, program, action="check", status=0):
        self.assertTrue(self.target.exists(), "missing isolated target grammar checker")
        original = program.encode()
        self.source.write_bytes(original)
        p = subprocess.run([self.target, action, self.source], capture_output=True, timeout=30)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(p.returncode, status, (program, p.stderr[:400]))
        if status:
            self.assertFalse(p.stdout)
            return json.loads(p.stderr)
        self.assertFalse(p.stderr)
        return p.stdout

    def execute(self, program):
        self.assertEqual(self.invoke(program), b"")
        c = self.invoke(program, "emit-c")
        app = self.root / "app"
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", app], input=c,
                       check=True, timeout=30)
        return subprocess.check_output([app], timeout=10)

    def test_legacy_default(self):
        self.source.write_text(EXAMPLE)
        for compiler in ("build/arnie", "build/bootstrap"):
            p = subprocess.run([compiler, "check", self.source, "--json"], capture_output=True)
            self.assertEqual(p.returncode, 1)
            self.assertEqual(json.loads(p.stderr)["code"], "E004")
        self.assertEqual(subprocess.check_output(["build/arnie", "run", "examples/naming.arn"]), b"42\n")

    def test_declared_function_and_record(self):
        self.assertEqual(self.execute(EXAMPLE), b"42\n")
        self.assertEqual(self.execute(EXAMPLE.replace("USER(", "USER_DATA(")
                                      .replace("THIS USER\n", "THIS USER_DATA\n")
                                      .replace("ACCOUNT: USER)", "ACCOUNT: USER_DATA)")), b"42\n")

    def test_kind_from_declaration(self):
        text = """IT'S SHOWTIME
    TALK TO THE HAND FETCH(21)

LEARN IT WELL FETCH(X: int) int
    TAKE IT BACK X * 2
"""
        self.assertEqual(self.execute(text), b"42\n")
        invalid = [
            (text.replace("FETCH(21)", "MISSING(21)"), "E019"),
            (text.replace("FETCH(21)", 'FETCH("x")'), "E010"),
            (text.replace("FETCH(21)", "FETCH()"), "E021"),
            (EXAMPLE.replace("USER_ID = 42", "UNKNOWN = 42"), "E024"),
            (EXAMPLE.replace("ACCOUNT.USER_ID", "ACCOUNT.OTHER"), "E024"),
            (EXAMPLE.replace("USER_ID = 42", "42"), "E024"),
            (EXAMPLE.replace("READ_ID(CURRENT_USER)", "driverMark(1)"), "E019"),
        ]
        for program, code in invalid:
            with self.subTest(code=code, program=program):
                for action in ("check", "emit-c"):
                    self.assertEqual(self.invoke(program, action, 1)["code"], code)

    def test_spelling_and_offsets(self):
        for name in ("userId", "UserId", "_NAME", "NAME_", "SOME__NAME", "2FAST",
                     "REPEAT", "A" * 64):
            text = f"# Zoë\r\nIT'S SHOWTIME\r\n    STAY HERE {name} = 1\r\n    TALK TO THE HAND 1\r\n"
            with self.subTest(name=name):
                d = self.invoke(text, status=1)
                start = text.encode().index(name.encode())
                self.assertEqual((d["code"], d["start"], d["end"]), ("E004", start, start+len(name)))
        for name in ("X", "HTTP_2", "REPEAT_COUNT", "A"*63):
            self.invoke(f"IT'S SHOWTIME\n    STAY HERE {name} = 1\n    STAY HERE _ = {name}\n")

    def test_interpolation_and_standard_operations(self):
        text = """IT'S SHOWTIME
    STAY HERE ITEMS = [1, 2]
    STAY HERE _ = list.append(ITEMS, 3)
    TALK TO THE HAND "lowerCase {list.length(ITEMS)}"
"""
        self.assertEqual(self.execute(text), b"lowerCase 2\n")
        bad = text.replace("length(ITEMS)", "length(items)")
        d = self.invoke(bad, status=1)
        self.assertEqual((d["code"], d["start"]), ("E004", bad.index("items")))

    def test_standard_type_is_not_a_user_binding(self):
        for text in (EXAMPLE.replace("ACCOUNT", "IoError"),
                     "IT'S SHOWTIME\n    STAY HERE X, IoError = 0\n",
                     "IT'S SHOWTIME\n    REPEAT IoError in [1]\n        TALK TO THE HAND 1\n"):
            with self.subTest(program=text):
                d = self.invoke(text, status=1)
                self.assertEqual((d["code"], d["start"]), ("E004", text.index("IoError")))

    def test_standard_type_is_not_a_member_name(self):
        main = "\n\nIT'S SHOWTIME\n    TALK TO THE HAND 42\n"
        for declaration in ("WHAT'S IN THIS USER\n    IoError: int",
                            "WHAT THE HELL ARE YOU STATE\n    IoError",
                            "WHAT THE HELL ARE YOU STATE\n    IoError(int)",
                            "TRUST ME READER\n    LEARN IT WELL IoError() int"):
            with self.subTest(declaration=declaration):
                start = declaration.index("IoError")
                for action in ("check", "emit-c"):
                    d = self.invoke(declaration + main, action, 1)
                    self.assertEqual((d["code"], d["start"], d["end"]), ("E004", start, start + 7))
        self.assertEqual(self.execute("LEARN IT WELL PASS(ERR: IoError) IoError\n"
                                      "    TAKE IT BACK ERR" + main), b"42\n")
