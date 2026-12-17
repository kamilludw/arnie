"""Check exact decimal cutoffs using independent integer arithmetic."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


OVERFLOW = 2**1024 - 2**970
MIN_INT = -(2**63)
HALF_UNIT = 5**1075


def fraction(units):
    return "0." + str(units).zfill(1075)


class Literals(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "café.arn"

    def write(self, *expressions):
        source = "IT'S SHOWTIME\r\n" + "".join(
            f"    TALK TO THE HAND {expr}\r\n" for expr in expressions)
        self.src.write_bytes(source.encode())

    def diagnostic(self, expr, code):
        self.write(expr)
        for flags in ([], ["--json"]):
            def run(binary):
                return subprocess.run(["build/" + binary, "check", self.src, *flags],
                                      capture_output=True, timeout=20)
            ref, actual = run("mixed"), run("arnie")
            self.assertEqual((ref.returncode, ref.stdout), (1, b""))
            if flags:
                self.assertEqual(json.loads(ref.stderr)["code"], code)
            self.assertEqual((actual.returncode, actual.stdout, actual.stderr),
                             (1, b"", ref.stderr))

    def test_overflow(self):
        for expr in [f"{OVERFLOW}.0", f"-000{OVERFLOW}.000", f"{OVERFLOW + 1}.1",
                     "9"*310 + ".0", f'"é {{{OVERFLOW}.0}}"', f"1.0 + {OVERFLOW}.0"]:
            with self.subTest(number=expr[:16]):
                self.diagnostic(expr, "E011")

    def test_rejection_precedes_generation(self):
        self.write(f"{OVERFLOW}.0")
        original = self.src.read_bytes()
        for action in ("fmt", "emit-c", "ir", "ir-opt", "emit-ir", "typecheck"):
            with self.subTest(action=action):
                p = subprocess.run(["build/arnie", action, self.src], capture_output=True, timeout=20)
                self.assertEqual(p.returncode, 1)
                self.assertFalse(p.stdout)
                self.assertIn(b"E011", p.stderr)
                self.assertEqual(self.src.read_bytes(), original)

    def test_rounding(self):
        floats = [f"{OVERFLOW - 1}.9999", f"-000{OVERFLOW - 1}.9", "0"*400 + "1.0",
                  "0." + "0"*323 + "5", fraction(HALF_UNIT - 1), "-" + fraction(HALF_UNIT),
                  fraction(HALF_UNIT + 1), fraction(HALF_UNIT) + "1",
                  "0." + "0"*2048 + "1", "1.00000000000000011102230246251565404236316680908203125"]
        self.write(*floats, str(MIN_INT), str(-MIN_INT-1), "-00" + str(-MIN_INT))
        want = "".join(format(float(x), ".17g")+"\n" for x in floats)
        want += f"{MIN_INT}\n{-MIN_INT-1}\n{MIN_INT}\n"
        p = subprocess.run(["build/arnie", "run", self.src], capture_output=True, timeout=20)
        self.assertEqual((p.returncode, p.stdout), (0, want.encode()))
        self.assertFalse(p.stderr, p.stderr[:180])

    def test_integer_limits(self):
        for expr in [str(-MIN_INT), str(MIN_INT-1), "-00"+str(1-MIN_INT),
                     "18446744073709551616", f"-({-MIN_INT})", f"-{MIN_INT}",
                     f"-({MIN_INT})", f"-({MIN_INT+1} - 1)"]:
            with self.subTest(expr=expr):
                self.diagnostic(expr, "E011")

    def test_malformed_decimals(self):
        for expr, code in [("1.", "E005"), ("-.5", "E004"), ("1.5e2", "E005"),
                           ("1.5E-23", "E005"), ("1.5e+", "E003"), ("1e3", "E003")]:
            with self.subTest(expr=expr):
                self.diagnostic(expr, code)
