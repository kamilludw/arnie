"""Program generation shares the verified interface path across build modes."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class Program(unittest.TestCase):
    def test_native_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "dispatch.arn"
            src.write_bytes(Path("examples/interfaces.arn").read_bytes())
            expected = Path("tests/output/interfaces.txt").read_bytes()
            exe = root / "dispatch"
            cache = root / "cache"
            for args in (["run", src], ["build", src, "-o", exe],
                         ["build", src, "-o", exe, "--cache", cache, "--jobs", "2"],
                         ["build", src, "-o", exe, "--cache", cache]):
                with self.subTest(args=args):
                    result = subprocess.run(["build/arnie", *args], capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertFalse(result.stderr)
                    if args[0] == "run":
                        self.assertEqual(result.stdout, expected)
                    else:
                        self.assertFalse(result.stdout)
                        self.assertEqual(subprocess.check_output([exe]), expected)
                        exe.unlink()

    def test_standalone_verifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "verify.arn"
            src.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE layouts = {"kind I": "interface", "kind R": "record", "names I": " R", "member I R": " R", "selected I.get": "I", "I.get": " int", "args I.get": " I int", "I.get@R": " int", "args I.get@R": " R int", "implementsMethod I.get@R": "I.get"}
    STAY HERE invoke = instruction("dispatch", "I.get", " I int", " int")
    TALK TO THE HAND validShape(instruction("pack", "R", " R", " I"), "", layouts)
    TALK TO THE HAND validShape(invoke, "", layouts)
    TALK TO THE HAND validShape(instruction("pack", "R", " int", " I"), "", layouts)
    TALK TO THE HAND validShape(instruction("call", "I.get", " I int", " int"), "", layouts)
    TALK TO THE HAND validShape(invoke, "", map.put(layouts, "args I.get@R", " R bool"))
    TALK TO THE HAND validShape(invoke, "", map.delete(layouts, "I.get@R"))
""")
            result = subprocess.run(["build/arnie", "run", src], capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b"AFFIRMATIVE\n" * 2 + b"NEGATIVE\n" * 4)
