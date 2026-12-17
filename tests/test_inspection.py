"""Compare the independent symbol inventory with the historical contract."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ENTRY = """I HAVE DETAILED FILES deep.lib
IT'S SHOWTIME
    TALK TO THE HAND lib.answer(42)
"""
API = """## A failure.
TURN IT ON WHAT THE HELL ARE YOU Trouble
    Missing

DO IT LEARN IT WELL old(n: int) (int, Trouble?)
    TALK TO THE HAND n
    TAKE IT BACK n, NO CHANCE

## Return the argument.
TURN IT ON LEARN IT WELL answer(n: int) int
    TAKE IT BACK n
"""


class Inspection(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.main = self.root / 'main file.arn'
        self.main.write_text(ENTRY)
        self.api = self.root / 'deep/lib/api.arn'
        self.api.parent.mkdir(parents=True)
        self.api.write_text(API)

    def compare(self, *args, status=0):
        def run(binary):
            p = subprocess.run(["build/" + binary, *args], capture_output=True, timeout=20)
            self.assertEqual(p.returncode, status, (binary, p.stderr))
            self.assertFalse(p.stdout if status else p.stderr)
            return p.stderr if status else p.stdout
        expected = run("mixed")
        self.assertEqual(run("arnie"), expected)
        return expected

    def test_filters_and_budgets(self):
        raw = self.compare("context", self.main)
        self.assertEqual(len(json.loads(raw)["symbols"]), 3)
        for action in ["describe", "context"]:
            for flags in [(), ("--name", "old"), ("--name", "ans"), ("--module", "."),
                          ("--module", "deep/lib", "--name", "answer"),
                          ("--name", "Trouble", "--module", "deep/lib", "--bytes", "64")]:
                with self.subTest(action=action, flags=flags):
                    self.compare(action, self.root, *flags)
            for size in [64, len(raw) - 1, len(raw), 2**63, 2**64 - 1]:
                report = self.compare(action, self.main, "--bytes", str(size))
                self.assertLessEqual(len(report), size)

    def test_kinds(self):
        for name in ["interfaces", "records", "layout", "returns", "functions", "optional",
                     "diagnostics", "testing", "stream", "graph"]:
            with self.subTest(name=name):
                self.compare("context", "examples/" + name + ".arn")
        self.main.write_text("""WHAT'S IN THIS Thing
    names: [string]
    data: {string: int}

LEARN IT WELL f(_: int, items: [Thing]) int
    TAKE IT BACK list.length(items)

IT'S SHOWTIME
    TALK TO THE HAND f(0, [])
""")
        self.compare("context", self.main)

    def test_options(self):
        for flags in [("--bytes", "63"), ("--bytes", "1a"), ("--bytes", str(2**64)),
                      ("--bytes", "-1"), ("--module", ""), ("--name",), ("--extra", "1"),
                      ("--name", "a", "--name", "b"), ("--bytes", "64", "--bytes", "65")]:
            with self.subTest(flags=flags):
                self.compare("describe", self.main, *flags, status=2)

    def test_fresh_check_precedes_filter(self):
        self.api.write_text(API.replace("old(", "new("))
        self.assertIn(b'"new"', self.compare("context", self.main))
        self.api.write_text(API.replace("TAKE IT BACK n,", "TAKE IT BACK NEGATIVE,"))
        for action in ["describe", "context"]:
            p = subprocess.run(["build/arnie", action, self.main, "--name", "answer",
                                "--bytes", "64"], capture_output=True)
            self.assertEqual((p.returncode, p.stdout), (1, b""))
            self.assertIn(b"E022", p.stderr)
