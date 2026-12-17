"""Read-only private driver planning must never grant a public host lookup."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class DriverNaming(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name, "private source")
        self.root.mkdir()
        self.src = self.root / "unrelated.arn"

    def plan(self, source, *flags, status=0):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        original = snapshot()
        p = subprocess.run(["python3", "-B", "tools/naming.py", "preview", source, *flags],
                           capture_output=True, timeout=30)
        self.assertEqual(snapshot(), original)
        self.assertEqual(p.returncode, status, (p.stdout[:400], p.stderr[:400]))
        return json.loads(p.stdout)

    def test_explicit_only(self):
        self.src.write_text("""IT'S SHOWTIME
    STAY HERE cursorIndex = driverMark(1)
    TALK TO THE HAND "driverMark={cursorIndex}"
""")
        self.assertFalse(self.plan(self.src, status=1)["files"])
        report = self.plan(self.src, "--driver")
        expected = self.src.read_text().replace("cursorIndex", "CURSOR_INDEX")
        self.assertEqual(report["files"], {self.src.name: expected})
        self.assertFalse(self.plan(self.src, status=1)["files"])
        for action in ["check", "resolve", "emit-c"]:
            p = subprocess.run(["build/arnie", action, self.src], capture_output=True)
            self.assertEqual(p.returncode, 1, (action, p.stderr))
        dest = self.root.parent / "migrated"
        dest.mkdir()
        (dest / self.src.name).write_text(expected)
        self.assertFalse(self.plan(self.src, "--driver", "--against", dest)["files"])

    def test_all_hosts_and_renamed_driver_file(self):
        original = Path("src/driver.arn").read_bytes()
        self.src.write_bytes(original)
        result = self.plan(self.src, "--driver")
        preview = result["files"][self.src.name]
        self.assertIn("LEARN IT WELL FAULT(CODE: int, OFFSET: int)", preview)
        self.assertIn("driverMark(OFFSET)", preview)
        self.assertEqual(re.findall(r"\bdriver[A-Z]\w*\(", preview),
                         re.findall(r"\bdriver[A-Z]\w*\(", original.decode()))
        self.assertEqual(original, Path("src/driver.arn").read_bytes())
        self.assertEqual(self.plan("src/driver.arn", "--driver")["files"]["driver.arn"], preview)

    def test_private_multifile(self):
        folder = self.root / "adapter"
        folder.mkdir()
        (folder / "edge.arn").write_text("""## Read a byte.
TURN IT ON DO IT LEARN IT WELL lookAt(offset: int) int
    TAKE IT BACK driverPeek(offset)
""")
        self.src.write_text("""I HAVE DETAILED FILES adapter

IT'S SHOWTIME
    TALK TO THE HAND adapter.lookAt(1)
""")
        result = self.plan(self.root, "--driver")
        self.assertIn("ADAPTER.LOOK_AT(1)", result["files"][self.src.name])
        self.assertIn("driverPeek(OFFSET)", result["files"]["ADAPTER/edge.arn"])
        self.assertEqual(len(result["files"]), 2)

    def test_invalid_private_calls(self):
        for call in ["driverUnknown()", "driverPeek()", 'driverMark("x")', "driverUsage(1)"]:
            self.src.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + call + "\n")
            result = self.plan(self.src, "--driver", status=1)
            self.assertTrue(result["issues"])
            self.assertFalse(result["files"])

    def test_ordinary_user_function_with_host_spelling(self):
        self.src.write_text("""LEARN IT WELL driverMark(index: int) int
    TAKE IT BACK index

IT'S SHOWTIME
    TALK TO THE HAND driverMark(7)
""")
        self.assertEqual(self.plan(self.src)["files"][self.src.name].count("DRIVER_MARK("), 2)

    def test_local_and_literal_do_not_import_a_host(self):
        self.src.write_text("""IT'S SHOWTIME
    STAY HERE driverMark = driverPeek(1)
    TALK TO THE HAND "driverMark(2) = {driverMark}"
""")
        preview = self.plan(self.src, "--driver")["files"][self.src.name]
        self.assertIn("DRIVER_MARK = driverPeek(1)", preview)
        self.assertIn('"driverMark(2) = {DRIVER_MARK}"', preview)
