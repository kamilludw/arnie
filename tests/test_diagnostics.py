"""Check return locations independently of the release replay."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class ReturnLocations(unittest.TestCase):
    def diagnostic(self, program, token):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "return.arn")
            path.write_bytes(program)
            result = subprocess.run(["build/arnie", "--legacy-names", "check", path, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        error = json.loads(result.stderr)
        self.assertEqual(error["code"], "E022")
        self.assertEqual(program[error["start"]:error["end"]], token)
        self.assertTrue(error["suggestion"])
        return error

    def test_entry_return(self):
        self.diagnostic(b"IT'S SHOWTIME\n    TAKE IT BACK", b"TAKE IT BACK")

    def test_missing_value(self):
        program = b"LEARN IT WELL answer() int\n    TAKE IT BACK\nIT'S SHOWTIME\n    TALK TO THE HAND answer()"
        error = self.diagnostic(program, b"TAKE IT BACK")
        self.assertEqual((error["expected"], error["received"]), ("int", "void"))
        self.assertEqual(error["related"][0]["start"], program.index(b"answer"))
