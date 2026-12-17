"""Cross-check independent aggregate diagnostics including byte sites."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


RECORD = "WHAT'S IN THIS Value\n    item: int\n"
ENUM = "WHAT THE HELL ARE YOU Event\n    Clear\n    Set(int)\n"
ENTRY = "IT'S SHOWTIME\n    "


class AggregateDiagnostics(unittest.TestCase):
    def diagnostic(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "types.arn"
            path.write_text(source.replace("\n", "\r\n"))
            def check(binary):
                p = subprocess.run(["build/" + binary, "check", path, "--json"],
                                   capture_output=True, timeout=10)
                self.assertEqual((p.returncode, p.stdout), (1, b""), p)
                return json.loads(p.stderr)
            expected = check("mixed")
            self.assertEqual(check("arnie"), expected)

    def test_headers(self):
        for source in [RECORD + "    item: bool", RECORD + "    link: Value?",
                       ENUM + "    Set(bool)", ENUM + "    another", ENUM + "    Nested(Event)"]:
            with self.subTest(source=source):
                self.diagnostic(source + "\n")

    def test_constructors(self):
        for expr in ["Value(item = 1, item = 2)", "Value(wrong = 2)", "Value()",
                     "Value(item = NEGATIVE)", "Value(4)", "Event.Unknown",
                     "Event.Set", "Event.Clear()", 'Event.Set("bad")']:
            with self.subTest(expr=expr):
                self.diagnostic(RECORD + ENUM + ENTRY + "STAY HERE _ = " + expr + "\n")

    def test_arms(self):
        clear = "        Clear\n            TALK TO THE HAND 0\n"
        for arm in ["", clear, "        Unknown\n", "        Set(_, _)\n",
                    "        Set(name: bool)\n", "        Set(n)\n            TALK TO THE HAND 1\n"]:
            with self.subTest(arm=arm):
                self.diagnostic(ENUM + ENTRY + "HOW DO I LOOK Event.Clear\n" + clear + arm)

    def test_builtins(self):
        for expr in ['string.concat("a", 1)', 'bytes.encode(3)', 'bytes.unknown()', 'string.missing()']:
            with self.subTest(expr=expr):
                self.diagnostic(ENTRY + "STAY HERE _ = " + expr + "\n")

    def test_invalid_fields(self):
        for suffix in ["    link: [Value?]", "    link: void", "    link: int??",
                       "WHAT'S IN THIS Value", "WHAT'S IN THIS bad"]:
            with self.subTest(suffix=suffix):
                self.diagnostic(RECORD + suffix + "\n")
        self.diagnostic(RECORD + ENTRY + "STAY HERE v = Value(item = 3)\n    v.item = 4\n")
        self.diagnostic(RECORD + ENTRY + "STAY HERE v = Value(item = 3\n")

    def test_print_bytes(self):
        self.diagnostic(ENTRY + 'TALK TO THE HAND bytes.encode("ab")\n')

    def test_shared_layout(self):
        # Two references to each previous node double size without doubling
        # the work. 2**63 fits size_t, 2**64 overflows.
        source = "WHAT'S IN THIS R0\n    number: int\n"
        for i in range(1, 62):
            source += f"WHAT'S IN THIS R{i}\n    left: R{i-1}\n    right: R{i-1}\n"
        self.diagnostic(source + ENTRY + "TALK TO THE HAND 1\n")

    def test_member_sites(self):
        with self.subTest("unknown method"):
            self.diagnostic(RECORD + ENTRY + "STAY HERE v = Value(item = 3)\n    TALK TO THE HAND v.item()\n")
        with self.subTest("immutable payload"):
            self.diagnostic(ENUM + ENTRY + "HOW DO I LOOK Event.Clear\n        Set(n)\n            n = 2\n")

    def test_forward_shared_layout_fits(self):
        # Every record references its child twice before the child is defined.
        # The largest by-value size is exactly 2**63 bytes.
        source = "".join(f"WHAT'S IN THIS R{i}\n    left: R{i-1}\n    right: R{i-1}\n"
                         for i in range(60, 0, -1))
        source += "WHAT'S IN THIS R0\n    number: int\n" + ENTRY + "TALK TO THE HAND 1\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.arn"
            path.write_text(source)
            for binary in ["mixed", "arnie"]:
                p = subprocess.run(["build/" + binary, "check", path], timeout=5, capture_output=True)
                self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b"", b""))
