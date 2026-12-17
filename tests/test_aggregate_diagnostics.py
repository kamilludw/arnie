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
