"""Stage target projects without modifying the source projects or path spellings."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


MAIN = """# café
I HAVE DETAILED FILES LIB_2.MATH_OPS

IT'S SHOWTIME
    TALK TO THE HAND MATH_OPS.TWICE(21)
"""
TWICE = """I HAVE DETAILED FILES HELPERS

## Double a number.
TURN IT ON LEARN IT WELL TWICE(X: int) int
    TAKE IT BACK HELPERS.ADD(X, X)
"""
ADD = """## Add two numbers.
TURN IT ON LEARN IT WELL ADD(X: int, Y: int) int
    TAKE IT BACK SUM(X, Y)
"""
SUM = """LEARN IT WELL SUM(X: int, Y: int) int
    TAKE IT BACK X + Y
"""


class TargetModules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        cls.target = Path(d.name) / "compiler"
        subprocess.run(["python3", "tools/target.py", "-o", cls.target], check=True, timeout=180)

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name) / "unrelated Path"
        self.root.mkdir()
        self.main = self.root / "app.arn"

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        return path

    def graph(self, module="LIB_2/MATH_OPS"):
        self.put("app.arn", MAIN)
        self.put(module + "/twice.arn", TWICE)
        self.put("HELPERS/Add numbers.arn", ADD)
        self.put("HELPERS/private.arn", SUM)

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def exercise(self, source, error=None):
        original = self.snapshot()
        for action in ("check", "emit-c"):
            r = subprocess.run([self.target, action, source], capture_output=True, timeout=20)
            self.assertEqual(self.snapshot(), original)
            if error:
                code, path, name = error
                self.assertEqual(r.returncode, 1, r.stderr[:400])
                self.assertEqual(r.stdout, b"")
                d = json.loads(r.stderr)
                self.assertEqual((d["code"], d["file"]), (code, str(path)))
                start = original[path].index(name.encode())
                self.assertEqual((d["start"], d["end"]), (start, start + len(name.encode())))
                continue
            self.assertEqual((r.returncode, r.stderr), (0, b""))
            if action == "check":
                self.assertFalse(r.stdout)
            else:
                app = self.root.parent / "out"
                subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", app], check=True,
                               input=r.stdout, timeout=30)
                self.assertEqual(subprocess.check_output([app], timeout=10), b"42\n")

    def test_preview(self):
        plan = json.loads(subprocess.check_output(
            ["python3", "tools/naming.py", "preview", "examples/modules.arn"]))
        self.assertFalse(plan["issues"])
        for name, contents in plan["files"].items():
            self.put(name, contents)
        self.exercise(self.root / "modules.arn")

    def test_transitive_root_relative_and_directory(self):
        self.graph()
        self.exercise(self.main)
        self.exercise(self.root)

    def test_component_case_on_disk(self):
        for module in ("lib_2/MATH_OPS", "LIB_2/math_ops"):
            with self.subTest(module=module):
                self.graph(module)
                self.exercise(self.main, ("E007", self.main, "LIB_2.MATH_OPS"))
                (self.root / module / "twice.arn").unlink()
                (self.root / module).rmdir()
                (self.root / module).parent.rmdir()

    def test_bad_import_spans(self):
        self.graph()
        for name in ("mixed", "Bad_Name", "NAME_", "_EDGE", "A__B", "2FAST", "REPEAT", "IoError"):
            with self.subTest(name=name):
                self.put("app.arn", MAIN.replace("MATH_OPS", name).replace("\n", "\r\n"))
                self.exercise(self.main, ("E004", self.main, name))
        file = self.put("LIB_2/MATH_OPS/twice.arn", "# Å\r\n" + TWICE.replace("HELPERS", "util"))
        self.put("app.arn", MAIN)
        self.exercise(self.main, ("E004", file, "util"))

    def test_qualified_diagnostics(self):
        self.graph()
        for name, code in (("OTHER", "E019"), ("SUM", "E007"), ("add", "E004")):
            with self.subTest(name=name):
                file = self.put("LIB_2/MATH_OPS/twice.arn", TWICE.replace(".ADD", "." + name))
                self.exercise(self.main, (code, file, name))

    def test_empty_module_and_cycle_spans(self):
        self.put("app.arn", MAIN)
        (self.root / "LIB_2/MATH_OPS").mkdir(parents=True)
        with self.subTest("empty"):
            self.exercise(self.main, ("E007", self.main, "LIB_2.MATH_OPS"))
        with self.subTest("cycle"):
            file = self.put("LIB_2/MATH_OPS/loop.arn", "# cliché\r\nI HAVE DETAILED FILES LIB_2.MATH_OPS\r\n")
            self.exercise(self.main, ("E009", file, "LIB_2.MATH_OPS"))

    def test_qualified_constructor(self):
        self.put("app.arn", MAIN.replace("MATH_OPS.TWICE(21)", "MATH_OPS.DATA_INFO(X = 42).X"))
        self.put("LIB_2/MATH_OPS/info.arn",
                 "## A value.\nTURN IT ON WHAT'S IN THIS DATA_INFO\n    X: int\n")
        self.exercise(self.main)
