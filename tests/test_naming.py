"""Opt-in migration previews. Production grammar and fixtures stay unchanged."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

TOOL = Path("tools/naming.py")
OLD = """WHAT'S IN THIS User
    userId: int

LEARN IT WELL readId(account: User) int
    TAKE IT BACK account.userId

IT'S SHOWTIME
    STAY HERE currentUser = User(userId = 42)
    TALK TO THE HAND readId(currentUser)
"""
NEW = """WHAT'S IN THIS USER
    USER_ID: int

LEARN IT WELL READ_ID(ACCOUNT: USER) int
    TAKE IT BACK ACCOUNT.USER_ID

IT'S SHOWTIME
    STAY HERE CURRENT_USER = USER(USER_ID = 42)
    TALK TO THE HAND READ_ID(CURRENT_USER)
"""


class Naming(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name, "source tree")
        self.root.mkdir()
        self.src = self.root / "main.arn"
        self.src.write_text(OLD)

    def cli(self, *args, status=0):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertTrue(TOOL.exists(), "missing isolated naming migration command")
        p = subprocess.run(["python3", "-B", TOOL, *args], capture_output=True, timeout=25)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertEqual(p.returncode, status, (p.stdout, p.stderr))
        return json.loads(p.stdout)

    def test_grammar(self):
        for name in ["X", "USER_ID", "HTTP_2", "READ_FILE", "REPEAT_COUNT", "A" * 63]:
            self.assertTrue(self.cli("name", name)["valid"])
        for name in ["_", "_NAME", "NAME_", "SOME__NAME", "2FAST", "userId", "UserId",
                     "A" * 64, "Å", "REPEAT", "AFFIRMATIVE", "NEGATIVE"]:
            self.assertFalse(self.cli("name", name, status=1)["valid"])

    def test_compatibility_gate(self):
        self.src.write_text(NEW)
        result = subprocess.run(["build/arnie", "check", self.src, "--json"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stderr)["code"], "E004")
        self.src.write_text(OLD)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.src]), b"42\n")
        self.assertEqual(subprocess.check_output(["build/arnie", "fmt", self.src, "--stdout"]), OLD.encode())

    def test_example_and_second_preview(self):
        self.assertEqual(self.cli("check", self.src)["issues"], [])
        plan = self.cli("preview", self.src)
        self.assertEqual(plan["files"], {"main.arn": NEW})
        migrated = self.root.parent / "migrated"
        migrated.mkdir()
        dest = migrated / "main.arn"
        dest.write_text(NEW)
        self.assertEqual(self.cli("preview", self.src, "--against", migrated)["files"], {})
        dest.write_text(NEW.replace("42", "43"))
        self.assertEqual(self.cli("preview", self.src, "--against", migrated)["files"], plan["files"])

    def test_collisions(self):
        self.src.write_text("""IT'S SHOWTIME
    STAY HERE userId = 1
    STAY HERE userID = 2
    STAY HERE repeat = userId + userID
    TALK TO THE HAND repeat
""")
        plan = self.cli("preview", self.src, status=1)
        self.assertEqual((plan["files"], plan["moves"]), ({}, []))
        self.assertEqual({i["target"] for i in plan["issues"]}, {"USER_ID", "REPEAT"})
        issue = next(i for i in plan["issues"] if i["target"] == "USER_ID")
        self.assertEqual([(s["path"], s["start"], s["end"]) for s in issue["sites"]],
                         [("main.arn", 28, 34), ("main.arn", 53, 59)])
        blocked = self.cli("preview", "examples/interfaces.arn", status=1)
        self.assertIn("METER", [i["target"] for i in blocked["issues"]])
        self.assertFalse(blocked["files"])
