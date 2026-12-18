"""Concrete interface calls lower to ordinary typed, verified functions."""
from pathlib import Path
import subprocess
import tempfile
import unittest

METER = """TRUST ME Reader
    LEARN IT WELL read(offset: int) int

WHAT'S IN THIS Meter
    value: int

YOU ARE JOHN CONNOR Reader for Meter
    LEARN IT WELL read(n: int) int
        TAKE IT BACK self.value + n

IT'S SHOWTIME
    STAY HERE meter = Meter(value = 40)
    TALK TO THE HAND meter.read(2)
    TALK TO THE HAND Reader.read(meter, 2)
"""


class Methods(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "case.arn"

    def cli(self, action, status=0, binary="arnie"):
        r = subprocess.run(["build/" + binary, action, self.src], capture_output=True, timeout=20)
        self.assertEqual(r.returncode, status, r.stderr[:240])
        self.assertFalse(r.stdout if status else r.stderr)
        return r.stderr if status else r.stdout

    def test_direct(self):
        self.src.write_text(METER)
        self.assertEqual(self.cli("run"), b"42\n42\n")
        self.assertEqual(self.cli("emit-c"), self.cli("emit-ir"))
        self.assertEqual(self.cli("ir").count(b"  call "), 2)
        self.assertEqual(self.cli("ir-opt").count(b"  call "), 2)
        self.assertEqual(self.cli("fmt", status=0), b"")
        self.assertEqual(self.src.read_text(), METER)

    def test_signatures(self):
        for old, new, message in [
            ("    LEARN IT WELL read(n", "    DO IT LEARN IT WELL read(n", "method signature mismatch"),
            ("read(n: int)", "read(n: bool)", "method signature mismatch"),
            ("read(n: int) int", "read(n: int) bool", "method signature mismatch"),
            ("read(n:", "other(n:", "undeclared method"),
            ("TRUST ME Reader", "TRUST ME Reader\n    LEARN IT WELL next() int", "missing method"),
            ("TAKE IT BACK self", "self = self", "immutable binding"),
            ("meter, 2", "meter, NEGATIVE", "argument type"),
            ("read(offset: int) int", "read(offset: int) int\n    LEARN IT WELL read() int", "duplicate"),
        ]:
            with self.subTest(message=message, new=new):
                self.src.write_text(METER.replace(old, new))
                self.assertIn(message.encode(), self.cli("check", 1))
                self.cli("emit-c", 1)

    def test_explicit(self):
        self.src.write_text(METER[:METER.index("YOU ARE")] + METER[METER.index("IT'S SHOWTIME"):])
        self.assertIn(b"methods require an explicit implementation", self.cli("check", 1))

    def test_order_and_ownership(self):
        self.src.write_text("""YOU ARE JOHN CONNOR Named for Name
    LEARN IT WELL label(n: int) string
        TAKE IT BACK "{self.text}{n}"

TRUST ME Named
    LEARN IT WELL label(index: int) string

WHAT'S IN THIS Name
    text: string

DO IT LEARN IT WELL make() Name
    TALK TO THE HAND 1
    TAKE IT BACK Name(text = string.concat("a", "b"))

DO IT LEARN IT WELL number() int
    TALK TO THE HAND 2
    TAKE IT BACK 3

IT'S SHOWTIME
    TALK TO THE HAND make().label(number())
    TALK TO THE HAND Named.label(make(), number())
""")
        c = self.root / "run.c"
        c.write_bytes(self.cli("emit-c"))
        exe = self.root / "run"
        subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", c, "-o", exe], check=True)
        r = subprocess.run([exe], capture_output=True, check=True)
        self.assertEqual(r.stdout, b"1\n2\nab3\n"*2)
        self.assertIn(b" live=0 live_bytes=0 ", r.stderr)

    def test_qualified_selection(self):
        source = """TRUST ME Left
    LEARN IT WELL pick() int

TRUST ME Right
    LEARN IT WELL pick() int

WHAT'S IN THIS Pair
    x: int
    y: int

YOU ARE JOHN CONNOR Left for Pair
    LEARN IT WELL pick() int
        TAKE IT BACK self.x

YOU ARE JOHN CONNOR Right for Pair
    LEARN IT WELL pick() int
        TAKE IT BACK self.y

IT'S SHOWTIME
    STAY HERE pair = Pair(x = 3, y = 4)
    TALK TO THE HAND Left.pick(pair)
    TALK TO THE HAND Right.pick(pair)
"""
        self.src.write_text(source)
        self.assertEqual(self.cli("run"), b"3\n4\n")
        self.src.write_text(source + "    TALK TO THE HAND pair.pick()\n")
        self.assertIn(b"ambiguous method", self.cli("check", 1))

    def test_expression_receivers(self):
        for expr in ["(meter)", "[meter][0]", "Meter(value = 40)"]:
            with self.subTest(expr=expr):
                self.src.write_text(METER.replace("meter.read", expr + ".read"))
                self.assertEqual(self.cli("run"), b"42\n42\n")

    def test_explicit_without_pair(self):
        self.src.write_text(METER[:METER.index("YOU ARE")] +
                            METER[METER.index("IT'S SHOWTIME"):].replace(
                                "    TALK TO THE HAND meter.read(2)\n", ""))
        self.assertIn(b"E024", self.cli("check", 1))
        self.cli("emit-c", 1)

    def test_dynamic_receiver_still_requires_lowering(self):
        self.src.write_text(METER.replace("IT'S SHOWTIME",
            "LEARN IT WELL use(x: Reader) int\n    TAKE IT BACK x.read(2)\n\nIT'S SHOWTIME"))
        self.cli("check")
        self.assertIn(b"unsupported IR declaration", self.cli("scanner-ir", 1))
        self.assertEqual(self.cli("emit-c"), self.cli("emit-ir"))
