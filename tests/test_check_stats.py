"""Check counters come from real name resolution and static match traversal."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class CheckStats(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name, "case.arn")

    def check(self, *flags, status=0):
        result = subprocess.run(["build/arnie", "check", self.path, *flags],
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertFalse(result.stdout if status else result.stderr)
        return result.stderr if status else result.stdout

    def stats(self, source):
        self.path.write_text(source)
        self.assertEqual(self.check(), b"")
        result = self.check("--stats")
        self.assertEqual(result, self.check("--stats"))
        return json.loads(result)

    def test_repeated_reads(self):
        for count in [1, 7, 39]:
            data = self.stats("IT'S SHOWTIME\n    STAY HERE x = 1\n" +
                              "    TALK TO THE HAND x\n" * count)
            self.assertEqual(data, dict(name_probes=count, emitted_bytes=0,
                                        match_dispatches=0, match_branches=0))

    def test_colliding_local_names(self):
        # These names share the same polynomial hash at multiplier 33.
        data = self.stats("""IT'S SHOWTIME
    STAY HERE xBA = 1
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE xAb = 2
        TALK TO THE HAND xBA
        TALK TO THE HAND xAb
    TALK TO THE HAND xBA
""")
        # One collision on declaration, three comparisons inside, one outside.
        self.assertEqual(data["name_probes"], 5)

    def test_nested_dispatch(self):
        data = self.stats("""WHAT THE HELL ARE YOU State
    Empty
    Full

LEARN IT WELL nested(item: State) int
    HOW DO I LOOK item
        Empty
            TAKE IT BACK 0
        Full
            HOW DO I LOOK item
                Empty
                    TAKE IT BACK 1
                Full
                    TAKE IT BACK 2

IT'S SHOWTIME
    TALK TO THE HAND 42
""")
        self.assertEqual((data["match_dispatches"], data["match_branches"]), (2, 4))

    def test_silent_on_errors(self):
        for stmt in ["STAY HERE a = 1\n    STAY HERE a = 2", "TALK TO THE HAND missing",
                     "STAY HERE n: int = NEGATIVE", "TALK TO THE HAND driverMark(1)"]:
            self.path.write_text("IT'S SHOWTIME\n    " + stmt + "\n")
            self.assertEqual(self.check("--stats", status=1), self.check(status=1))
        self.assertIn(b"usage:", self.check("--json", "--stats", status=2))
        self.assertIn(b"usage:", self.check("--stats", "--json", status=2))

    def test_generated_switch(self):
        code = subprocess.check_output(["build/arnie", "emit-c", "examples/dispatch.arn"])
        self.assertEqual(code.count(b"\nswitch ("), 1)
        self.assertEqual(code.count(b"\ncase "), 3)
