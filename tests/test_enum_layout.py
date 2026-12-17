"""Exercise the checked report and C layout without the bootstrap compiler."""
from pathlib import Path
import subprocess
import tempfile
import unittest


SOURCE = """WHAT'S IN THIS Box
    value: int

WHAT THE HELL ARE YOU State
    Off
    On

WHAT THE HELL ARE YOU Event
    Nil
    Pair(bool, int)
    Flags(bool, bool, bool)
    Data(bytes, string, bool)
    Read(float)

IT'S SHOWTIME
    TALK TO THE HAND State.On != State.Off
    TALK TO THE HAND Event.Flags(NEGATIVE, NEGATIVE, AFFIRMATIVE) != Event.Nil
"""
EXPECTED = (b"State size=1 align=1 tag=1 payload=0 offset=1\n"
            b"Event size=32 align=8 tag=1 payload=24 offset=8\n")


class EnumLayout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "sample.arn"
        self.src.write_text(SOURCE)

    def cli(self, *args, binary="arnie", status=0):
        p = subprocess.run(["build/" + binary, *args], capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, p.stderr[:500])
        self.assertFalse(p.stdout if status else p.stderr)
        return p.stderr if status else p.stdout

    def test_report(self):
        self.assertEqual(self.cli("layout", self.src), EXPECTED)
        self.assertEqual(self.cli("layout", "examples/stream.arn"), b"")
        self.src.write_text(SOURCE.replace("State.On != State.Off", "State.On"))
        self.assertIn(b"E010", self.cli("layout", self.src, status=1))
        self.cli("layout", self.src, "--json", status=2)

    def test_tag_boundaries(self):
        for n, width in [(256, 1), (257, 2), (65536, 2), (65537, 4)]:
            self.src.write_text("WHAT THE HELL ARE YOU State\n" +
                "".join(f"    V{i}\n" for i in range(n)) +
                "\nIT'S SHOWTIME\n    TALK TO THE HAND State.V0 != State.V1\n")
            self.assertEqual(self.cli("layout", self.src),
                             f"State size={width} align={width} tag={width} payload=0 offset={width}\n".encode())

    def test_abi(self):
        c = self.root / "program.c"
        c.write_bytes(self.cli("emit-c", self.src) + b'''
#include <stddef.h>
_Static_assert(sizeof(Enum1)==1 && _Alignof(Enum1)==1, "unit");
_Static_assert(sizeof(Enum2)==32 && _Alignof(Enum2)==8, "event");
_Static_assert(sizeof(((Enum2*)0)->tag)==1 && offsetof(Enum2,data)==8, "tag");
_Static_assert(sizeof(((Enum2*)0)->data.a2)==3, "flags");
_Static_assert(offsetof(Enum2,data.a1.p1)==16, "pair");
_Static_assert(offsetof(Enum2,data.a3.p2)==24, "buffer");
''')
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", self.root / "program"], check=True)
        self.assertEqual(subprocess.check_output([self.root / "program"]), b"AFFIRMATIVE\nAFFIRMATIVE\n")

    def test_shared_usage(self):
        usage = self.cli(status=2)
        self.assertEqual(usage, self.cli(binary="mixed", status=2))
        for action in ["layout", "driver-ir", "driver-c", "fmt-driver", "scanner-ir", "rebuild-c"]:
            self.assertIn(action.encode(), usage)
