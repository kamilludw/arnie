"""Explicit IR converts concrete receivers and dispatches by active type."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class InterfaceIR(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.src = self.root / "main.arn"

    def invoke(self, action, status=0):
        p = subprocess.run(["build/arnie", action, self.src], capture_output=True, timeout=20)
        self.assertEqual(p.returncode, status, p.stderr[:250])
        self.assertFalse(p.stderr if not status else p.stdout)
        return p.stderr if status else p.stdout

    def program(self, source, expected):
        self.src.write_text(source)
        self.invoke("check")
        for action in ("ir", "ir-opt"):
            graph = self.invoke(action)
            self.assertIn(b"  pack ", graph)
            self.assertIn(b"  dispatch ", graph)
        exe = self.root / "test"
        subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c", "-", "-o", exe],
                       input=self.invoke("emit-ir"), check=True)
        result = subprocess.run([exe], capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr[:300])
        self.assertEqual(result.stdout, expected)
        self.assertRegex(result.stderr, rb"^ARC allocations=\d+ live=0 live_bytes=0 retains=\d+ releases=\d+\n\Z")

    def test_example(self):
        self.program(Path("examples/interfaces.arn").read_text(), Path("tests/output/interfaces.txt").read_bytes())
        self.assertIn(b"unsupported IR declaration", self.invoke("scanner-ir", 1))
        self.assertEqual(self.invoke("emit-c"), self.invoke("emit-ir"))

    def test_shared_receivers(self):
        sources = Path("tests/interfaces.sh").read_text().split("<<'ARN'\n")[1:4]
        for text, expected in zip(sources, [b"1\nab\n1\nab!\n1\nab\n", b"ab\nnew\n", b"1\n3\n"]):
            with self.subTest(expected=expected):
                self.program(text.split("\nARN\n")[0] + "\n", expected)

    def test_enum_and_record(self):
        source = """TRUST ME Value
    LEARN IT WELL get(delta: int) int

WHAT THE HELL ARE YOU Switch
    On(string)
    Off

WHAT'S IN THIS Item
    n: int

YOU ARE JOHN CONNOR Value for Item
    LEARN IT WELL get(delta: int) int
        TAKE IT BACK self.n + delta

YOU ARE JOHN CONNOR Value for Switch
    LEARN IT WELL get(delta: int) int
        HOW DO I LOOK self
            On(label)
                TAKE IT BACK string.length(label) + delta
            Off
                TAKE IT BACK delta

LEARN IT WELL read(v: Value) int
    TAKE IT BACK Value.get(v, 2)

IT'S SHOWTIME
    TALK TO THE HAND read(Item(n = 40))
    TALK TO THE HAND read(Switch.On(string.concat("a", "b")))
"""
        self.program(source, b"42\n4\n")
        self.src.write_text(source.replace("read(Item(n = 40))", "read(1)"))
        for action in ("ir", "ir-opt", "emit-ir"):
            self.assertIn(b"E010", self.invoke(action, 1))
