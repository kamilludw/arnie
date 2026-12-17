"""Reviewed choices must stay explicit, site-specific and reproducible."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

REVIEWED = {
    "accounting": ["INPUT_BOX"], "borrow": ["SOURCE_SHELF"],
    "declarations": ["INPUT_BATCH", "SAMPLE_BATCH"], "field": ["STATUS_FLAG"],
    "forward": ["INPUT_BOX"], "interfaces": ["SAMPLE_METER"],
    "inventory": ["START_COUNTER"], "lists": ["CURRENT_TOKEN"],
    "records": ["INPUT_TICKET"], "selection": ["SAMPLE_PAIR"],
    "signal": ["CURRENT_READING"], "snapshot": ["CURRENT_TICKET"],
    "strings": ["GREETING"], "tree": ["EXPRESSION_TREE"],
}


class ReviewedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.out = Path(temp.name)
        stage = cls.out / "compiler"
        subprocess.run(["python3", "-B", "tools/target.py", "--self-host", "--choices",
                        "tools/target/scanner-names.json", "-o", stage], check=True, timeout=180)
        cls.compiler = stage / "arnie"

    def preview(self, source, *opts, status=0):
        p = subprocess.run(["python3", "-B", "tools/naming.py", "preview", source, *opts],
                           capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, (p.stderr, p.stdout[:300]))
        return json.loads(p.stdout)

    def test_reviewed_graphs(self):
        for name, targets in REVIEWED.items():
            with self.subTest(name=name):
                source = Path("examples", name + ".arn")
                choices = Path("tools/example-choices", name + ".json")
                original = source.read_bytes()
                raw = self.preview(source, status=1)
                self.assertEqual([r["code"] for r in raw["issues"]], ["collision"] * len(targets))
                self.assertEqual((raw["files"], raw["moves"]), ({}, []))
                self.assertTrue(choices.is_file(), raw["issues"])
                rows = json.loads(choices.read_text())
                self.assertEqual([r["target"] for r in rows], targets)
                for row in rows:
                    self.assertEqual(row["path"], source.name)
                    self.assertEqual(row["sha256"], hashlib.sha256(original).hexdigest())
                    self.assertEqual(original[row["start"]:row["end"]], row["name"].encode())
                plan = self.preview(source, "--choices", choices, "--members")
                self.assertEqual((plan["issues"], plan["moves"]), ([], []))
                self.assertEqual(list(plan["files"]), [source.name])
                staged = self.out / source.name
                staged.write_bytes(plan["files"][source.name].encode())
                for target in targets:
                    self.assertGreaterEqual(staged.read_bytes().count(target.encode()), 2)
                if name == "declarations":
                    self.assertIn(b"INPUT_BATCH.FIRST + INPUT_BATCH.LAST", staged.read_bytes())
                    self.assertIn(b"TOTAL(SAMPLE_BATCH)", staged.read_bytes())
                if name == "selection":
                    links = [m for m in plan["members"] if m["kind"] == "method"]
                    self.assertEqual([m["owner"] for m in links], ["First", "Last"])
                    self.assertEqual(len({m["definition"]["start"] for m in links}), 2)
                if name == "lists":
                    self.assertIn(b'"{I} {CURRENT_TOKEN.TEXT}"', staged.read_bytes())
                again = self.preview(source, "--choices", choices, "--against", self.out)
                self.assertEqual(again, {"issues": [], "moves": [], "files": {}})
                subprocess.run([self.compiler, "check", staged], check=True, timeout=20)
                got = subprocess.run([self.compiler, "run", staged], capture_output=True, timeout=30)
                expected = Path("tests/output", name + ".txt").read_bytes()
                self.assertEqual((got.returncode, got.stdout, got.stderr), (0, expected, b""))
                self.assertEqual(original, source.read_bytes())

    def test_uppercase_formatting(self):
        for name in REVIEWED:
            with self.subTest(name=name):
                source = Path("examples", name + ".arn")
                review = Path("tools/example-choices", name + ".json")
                plan = self.preview(source, "--choices", review)
                staged = self.out / source.name
                expected = plan["files"][source.name].encode()
                staged.write_bytes(expected)
                self.assertEqual(subprocess.check_output([self.compiler, "fmt", staged, "--stdout"]), expected)
                subprocess.run([self.compiler, "fmt", staged, "--check"], check=True)
                self.assertEqual(staged.read_bytes(), expected)

    def test_keyword_boundaries_and_interpolation(self):
        program = """LEARN IT WELL REPEAT_COUNT(N: int) int
    TAKE IT BACK (N - 1)

IT'S SHOWTIME
    STAY HERE VALUES = [43]
    TALK TO THE HAND "unchanged REPEAT_COUNT ( ) {REPEAT_COUNT(VALUES[0])}"
    TALK TO THE HAND (VALUES[0] - 1)
    TALK TO THE HAND -VALUES[0]
"""
        source = self.out / "boundaries.arn"
        source.write_text(program.replace("COUNT(N", "COUNT (N").replace("VALUES[", "VALUES ["))
        self.assertEqual(subprocess.check_output([self.compiler, "fmt", source, "--stdout"]),
                         program.encode())
        source.write_text(program)
        subprocess.run([self.compiler, "fmt", source, "--check"], check=True)
