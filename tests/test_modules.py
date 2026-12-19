import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ARNIE = Path("build/arnie").resolve()
MAIN = """I HAVE DETAILED FILES maths

IT'S SHOWTIME
    TALK TO THE HAND maths.twice(21)
"""
LIB = """## Double the input.
TURN IT ON LEARN IT WELL twice(n: int) int
    TAKE IT BACK plus(n, n)
"""
PLUS = """LEARN IT WELL plus(a: int, b: int) int
    TAKE IT BACK a + b
"""


class Modules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.arn"
        self.main.write_text(MAIN)
        self.lib = self.root / "maths"
        self.lib.mkdir()
        self.a = self.lib / "a.arn"
        self.z = self.lib / "z.arn"
        self.z.write_text(PLUS)
        self.a.write_text(LIB)

    def command(self, *args, rc=0):
        p = subprocess.run([ARNIE, "--legacy-names", *args], cwd=self.root, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, rc, p.stderr)
        return p.stdout if not rc else p.stderr

    def reject(self, message):
        error = json.loads(self.command("check", "main.arn", "--json", rc=1))
        self.assertIn(message, error["message"])
        return error

    def test_order(self):
        code = self.command("emit-c", "main.arn")
        self.a.unlink()
        self.z.unlink()
        self.a.write_text(LIB)
        self.z.write_text(PLUS)
        self.assertEqual(code, self.command("emit-c", "main.arn"))
        self.command("build", ".", "-o", "program")
        self.assertEqual(subprocess.check_output([self.root / "program"]), b"42\n")
        self.command("build", "main.arn", "-o", self.a, rc=2)
        self.assertEqual(self.a.read_text(), LIB)
        self.command("fmt", "main.arn", "--check")
        self.command("fmt", self.a, "--check")

    def test_errors(self):
        for call, msg in [("maths.plus(1, 2)", "private"), ("maths.absent()", "unknown"),
                          ("twice(21)", "unknown"), ("42", "unused import"),
                          ('maths.twice("x")', "type")]:
            self.main.write_text(MAIN.replace("maths.twice(21)", call))
            self.reject(msg)
        self.main.write_text(MAIN)
        self.a.write_text(LIB.split("\n", 1)[1])
        error = self.reject("documentation")
        self.assertTrue(error["file"].endswith("maths/a.arn"))
        self.assertEqual(error["line"], 1)
        self.a.write_text(LIB + PLUS)
        self.reject("duplicate function")
        self.a.write_text(LIB + "IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
        self.reject("entry point")
        self.a.write_text(LIB + "I HAVE DETAILED FILES maths\n")
        self.reject("before declarations")
        self.main.write_text(MAIN.replace("maths", "absent"))
        self.reject("module")

    def test_graph(self):
        extra = self.root / "util"
        extra.mkdir()
        other = extra / "shared.arn"
        other.write_text("I HAVE DETAILED FILES maths\n" + LIB + PLUS)
        self.a.write_text("I HAVE DETAILED FILES util\n" + LIB.replace("plus(n, n)", "util.twice(n)"))
        self.reject("cycle")
        other.write_text(LIB + PLUS)
        self.main.write_text("I HAVE DETAILED FILES util\n" + MAIN.replace("(21)", "(util.twice(11))"))
        self.assertEqual(self.command("run", "main.arn"), b"44\n")

    def test_types_and_calls(self):
        self.a.write_text("""## Numeric box.
TURN IT ON WHAT'S IN THIS Box
    value: int

## Print a box.
TURN IT ON DO IT LEARN IT WELL show(b: Box) void
    TALK TO THE HAND b.value
    TAKE IT BACK

## Pair of numbers.
TURN IT ON LEARN IT WELL pair() (int, int)
    TAKE IT BACK 40, 2
""")
        self.main.write_text(MAIN.split("    TALK")[0] + """    STAY HERE a, b = maths.pair()
    STAY HERE box: maths.Box = maths.Box(value = a + b)
    maths.show(box)
""")
        self.assertEqual(self.command("run", "main.arn"), b"42\n")
        self.a.write_text(self.a.read_text().replace("TURN IT ON WHAT", "WHAT"))
        self.reject("private")

    def test_imports_never_run_cases(self):
        self.main.write_text(MAIN + '\nCOME OVER AND FIND OUT "root"\n    NO FEAR AFFIRMATIVE\n')
        self.z.write_text(PLUS + '\nCOME OVER AND FIND OUT "hidden"\n    NO FEAR NEGATIVE\n')
        self.assertNotIn(b'hidden', self.command("test", "main.arn"))

    def test_file_boundary(self):
        self.z.write_text("    TAKE IT BACK 1\n")
        self.a.write_text(LIB.split("    TAKE")[0])
        self.reject("indentation")

    def test_nested_import_and_diagnostics(self):
        self.lib.rename(self.root / "temp")
        (self.root / "tools").mkdir()
        (self.root / "temp").rename(self.root / "tools/maths")
        self.main.write_text(MAIN.replace("FILES maths", "FILES tools.maths"))
        self.assertEqual(self.command("run", "main.arn"), b"42\n")
        self.main.write_text(self.main.read_text().replace("21", "NEGATIVE"))
        error = self.reject("type")
        self.assertTrue(error["related"][0]["file"].endswith("maths/a.arn"))
        self.assertEqual(error["related"][0]["line"], 2)

    def test_no_entry_continuation(self):
        for prefix in ["", "# hidden\n", "I HAVE DETAILED FILES maths\n"]:
            self.a.write_text(prefix + "    TALK TO THE HAND 99\n" + LIB)
            if prefix.startswith("I"):
                (self.root / "other").mkdir()
                (self.root / "other/x.arn").write_text(PLUS)
                self.a.write_text(self.a.read_text().replace("FILES maths", "FILES other"))
            self.reject("indentation")

    def test_private_sibling_formatter(self):
        self.command("fmt", self.z, "--check")
        self.assertEqual(self.command("fmt", self.z, "--stdout"), PLUS.encode())

    def test_parallel_effect_chain(self):
        self.main.write_text("I HAVE DETAILED FILES m0\n\nIT'S SHOWTIME\n    m0.report()\n")
        for i in range(32):
            folder = self.root / f"m{i}"
            folder.mkdir()
            dependency = f"I HAVE DETAILED FILES m{i+1}\n\n" if i < 31 else ""
            call = f"m{i+1}.report()" if dependency else "TALK TO THE HAND 42"
            (folder / "lib.arn").write_text(
                dependency + "## Print the answer.\nTURN IT ON DO IT LEARN IT WELL report() void\n"
                f"    {call}\n    TAKE IT BACK\n")
        expected = self.command("emit-c", self.main)
        self.assertEqual(expected, self.command("emit-c", self.main, "--jobs", "2"))
