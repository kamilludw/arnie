"""Compile-time arithmetic follows immutable int values through lexical scopes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class ImmutableArithmetic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name, "numbers.arn")

    def check(self, body, code=None):
        self.src.write_bytes(("IT'S SHOWTIME\n" + body + "\n").encode())
        for app in ("build/bootstrap", "build/arnie"):
            with self.subTest(body=body, app=app):
                p = subprocess.run([app, "check", self.src, "--json"], capture_output=True)
                self.assertEqual(p.returncode, int(code is not None), p.stderr)
                if code:
                    d = json.loads(p.stderr)
                    point = len(self.src.read_bytes()) - 1
                    self.assertEqual((d["code"], d["line"], d["column"], d["start"], d["end"]),
                                     (code, body.count("\n")+2, len(body.splitlines()[-1])+1, point, point))
                    p = subprocess.run([app, "emit-c", self.src], capture_output=True)
                    self.assertEqual((p.returncode, p.stdout), (1, b""))
                    self.assertIn(code.encode(), p.stderr)

    def test_zero(self):
        self.check("    STAY HERE zero = 0\n    TALK TO THE HAND 1 / zero", "E012")
        self.check("    STAY HERE n: int = 7\n    STAY HERE z = n - 7\n"
                   "    STAY HERE other = z\n    TALK TO THE HAND 5 % other", "E012")
        self.check("    STAY HERE n = 3\n    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                   "        TALK TO THE HAND 9 / (n * n - 9)", "E012")

    def test_overflow(self):
        self.check("    STAY HERE high = 9223372036854775807\n    TALK TO THE HAND high + 1", "E011")
        self.check("    STAY HERE low = -9223372036854775808\n    TALK TO THE HAND low / -1", "E011")

    def test_unknown(self):
        self.check("    LIQUID METAL zero = 0\n    TALK TO THE HAND 1 / zero")
        self.check("    LIQUID METAL n = 0\n    n = 2\n    STAY HERE copy = n\n    TALK TO THE HAND 4 / copy")
        self.check("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n        STAY HERE n = 0\n"
                   "        TALK TO THE HAND n\n    STAY HERE n = 1\n    TALK TO THE HAND 4 / n")
