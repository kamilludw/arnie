"""Verify locations against the legacy compiler and exercise both IR paths."""
from pathlib import Path
import subprocess
import tempfile
import unittest


ENTRY = "IT'S SHOWTIME\n"
OPTIONAL = ENTRY + """    LIQUID METAL total: int? = 1
    WHAT IF THIS IS A DREAM total != NO CHANCE
"""
READ = "        TALK TO THE HAND total\n"
PAIR = """WHAT THE HELL ARE YOU Problem
    Missing

LEARN IT WELL get(n: int) (int, Problem?)
    TAKE IT BACK n, NO CHANCE

""" + ENTRY
CALL = "    LIQUID METAL value, issue = get(1 + 2)\n"


class FlowLocations(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name, 'flow.arn')

    def compare(self, text):
        self.path.write_bytes(text.replace("\n", "\r\n").encode())
        for options in [("--json",), ()]:
            with self.subTest(text=text, options=options):
                def check(name):
                    result = subprocess.run(["build/" + name, "check", self.path, *options],
                                            capture_output=True, timeout=10)
                    self.assertEqual((result.returncode, result.stdout), (1, b""), result)
                    return result.stderr
                self.assertEqual(check("arnie"), check("mixed"))

    def test_proof_history(self):
        for branch in ["", "        total = NO CHANCE\n",
                       "        REPEAT NEGATIVE\n            ABORT MISSION\n",
                       "        WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                       "            total = 42\n        I GUESS NOT\n            total = 24\n"]:
            self.compare(OPTIONAL + branch + READ if branch else
                         ENTRY + "    STAY HERE total: int? = 1\n" + READ[4:])
        self.compare(OPTIONAL + "        total = 42\n"
                     "        WHAT IF THIS IS A DREAM total != NO CHANCE\n"
                     "            REPEAT\n    " + READ)

    def test_result_reads(self):
        for body in ["    TALK TO THE HAND value\n", "    value += 1\n",
                     "    WHAT IF THIS IS A DREAM issue != NO CHANCE\n"
                     "        TALK TO THE HAND value\n",
                     "    WHAT IF THIS IS A DREAM issue == NO CHANCE\n"
                     "        issue = NO CHANCE\n        TALK TO THE HAND value\n"]:
            self.compare(PAIR + CALL + body)

    def test_unchecked_error(self):
        for body in ["", "    REPEAT\n        ABORT MISSION\n", "    issue = NO CHANCE\n"]:
            self.compare(PAIR + CALL + body)
        self.compare(PAIR + "    STAY HERE value, _ = get(1 + 2)\n")
        self.compare(PAIR + "    REPEAT\n    " + CALL + "        GO ON\n")

    def test_incomplete_loop_body(self):
        self.compare(ENTRY + "    REPEAT\n    TALK TO THE HAND 1\n")

    def test_new_proof_inside_branch(self):
        self.compare(OPTIONAL + "        total = 42\n"
                     "        WHAT IF THIS IS A DREAM total != NO CHANCE\n"
                     "            REPEAT\n        " + READ)

    def test_absence_initializer(self):
        text = ENTRY + """    LIQUID METAL item: int? = NO CHANCE
    WHAT IF THIS IS A DREAM item == NO CHANCE
        item = 42
    WHAT IF THIS IS A DREAM item != NO CHANCE
        TALK TO THE HAND item
"""
        self.path.write_text(text)
        result = subprocess.run(["build/arnie", "run", self.path], capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"42\n", b""))
        for annotation in ["", ": int"]:
            self.path.write_text(ENTRY + f"    STAY HERE item{annotation} = NO CHANCE\n")
            result = subprocess.run(["build/arnie", "check", self.path], capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"E010", result.stderr)

    def test_nested_optional(self):
        self.compare(ENTRY + "    STAY HERE count: int?? = 1\n")

    def test_compound_assignment_invalidates_proof(self):
        statement = "        total += 4\n"
        self.compare(OPTIONAL + statement + READ)
        self.compare(ENTRY + "    LIQUID METAL total: int? = 1\n    total += 4\n")
        for operator, answer in [("+=", 5), ("-=", -3), ("*=", 4), ("/=", 0)]:
            with self.subTest(operator=operator):
                self.path.write_text(OPTIONAL + statement.replace("+=", operator) +
                                     "    WHAT IF THIS IS A DREAM total != NO CHANCE\n" + READ)
                result = subprocess.run(["build/arnie", "run", self.path], capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, f"{answer}\n".encode(), b""))
