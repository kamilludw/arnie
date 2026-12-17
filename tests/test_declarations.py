"""Structured diagnostics for signatures, type annotations and their uses."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class Declarations(unittest.TestCase):
    def reject(self, code, header="", body="TALK TO THE HAND 1"):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "declarations.arn"
            path.write_text(header + "IT'S SHOWTIME\n    " + body + "\n")
            def check(binary):
                p = subprocess.run(["build/" + binary, "check", path, "--json"],
                                   capture_output=True, timeout=20)
                self.assertEqual((p.returncode, p.stdout), (1, b""), p)
                return json.loads(p.stderr)
            reference = check("mixed")
            self.assertEqual(reference["code"], code)
            self.assertEqual(check("arnie"), reference)

    def test_signature(self):
        for signature in ["(x: int)", "(x) int", "(x: int, y) int", "(_) int"]:
            with self.subTest(signature=signature):
                self.reject("E017", f"LEARN IT WELL test{signature}\n    TAKE IT BACK 1\n")

    def test_scope(self):
        self.reject("E009", "LEARN IT WELL copy(a: int, b: bool, a: int) int\n    TAKE IT BACK a\n")
        self.reject("E009", "LEARN IT WELL copy(a: int) int\n    TAKE IT BACK a\n", "STAY HERE copy = 1")

    def test_unused_parameter(self):
        self.reject("E014", "LEARN IT WELL answer(unused: int) int\n    TAKE IT BACK 42\n")

    def test_void_value(self):
        for prefix in ["TALK TO THE HAND ", "STAY HERE ignored = "]:
            with self.subTest(prefix=prefix):
                self.reject("E020", "LEARN IT WELL finish() void\n    TAKE IT BACK\n", prefix + "finish()")

    def test_maps(self):
        for key in ["int", "bool", "float"]:
            with self.subTest(key=key):
                self.reject("E017", body=f"STAY HERE m: {{{key}: int}} = {{}}")
        self.reject("E005", body='STAY HERE m = {"name" 1}')

    def test_active_storage(self):
        # Growing the active local table must fail before unused-local checks.
        body = "\n    ".join(f"STAY HERE x{i} = 0" for i in range(2**18 + 1))
        self.reject("E008", body=body)

    def test_contextual_map_updates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "updates.arn"
            path.write_text("""IT'S SHOWTIME
    STAY HERE names: {string: int} = map.put(map.delete({}, "unused"), "key", 3)
    TALK TO THE HAND map.length(names)
""")
            for binary in ["mixed", "arnie"]:
                result = subprocess.run(["build/" + binary, "run", path], capture_output=True, timeout=20)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"1\n", b""))
