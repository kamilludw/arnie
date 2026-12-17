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

    def test_interfaces_and_members(self):
        self.src.write_text(Path("examples/interfaces.arn").read_text().replace("meter", "device"))
        data = self.cli("preview", self.src)["files"]["main.arn"]
        for text in ["LEARN IT WELL READ(OFFSET: int)", "READER for METER",
                     "self.VALUE + N", "METER(VALUE = 40)", "DEVICE.READ(2)",
                     "READER.READ(DEVICE, 2)", "SOURCE.READ(2)"]:
            self.assertIn(text, data)
        self.src.write_text(OLD.replace("userId: int", "userId: int\n    userID: int")
                           .replace("userId = 42", "userId = 42, userID = 1"))
        self.assertIn("USER_ID", [i["target"] for i in self.cli("check", self.src, status=1)["issues"]])

    def test_variants_arms_and_guards(self):
        out = self.cli("preview", "examples/match.arn")["files"]["match.arn"]
        for text in ["DELIVERY.SENT(", "SENT(_, COUNT)", "TAKE IT BACK COUNT", "PENDING"]:
            self.assertIn(text, out)
        out = self.cli("preview", "examples/checkedpair.arn")["files"]["checkedpair.arn"]
        for text in ["_, _ = PAIR(", "ERR != NO CHANCE", "PROBLEM.MISSING(TEXT)", "string.concat("]:
            self.assertIn(text, out)

    def test_loops_and_interpolation(self):
        self.src.write_bytes(b"""# userId\r
IT'S SHOWTIME\r
    STAY HERE names = ["userId"]\r
    REPEAT i, userId in names\r
        TALK TO THE HAND "userId {i} {string.length(userId)} \\{userId\\} {userId}"\r
    REPEAT i, userID in names\r
        TALK TO THE HAND "nested {i} {string.concat("userId {userID}", userID)}"\r
""")
        out = self.cli("preview", self.src)["files"]["main.arn"]
        self.assertIn('# userId\r\n', out)
        self.assertEqual(out.count("REPEAT I, USER_ID in NAMES"), 2)
        self.assertIn(r'userId {I} {string.length(USER_ID)} \{userId\} {USER_ID}', out)
        self.assertIn('string.concat("userId {USER_ID}", USER_ID)', out)
        arguments = self.cli("preview", "examples/arguments.arn")["files"]["arguments.arn"]
        self.assertIn('ioStdout(bytes.encode("{WORD}', arguments)
        self.assertIn('ioArgument(0)', arguments)

    def test_nested_imports(self):
        folder = self.root / "pkg" / "maths"
        folder.mkdir(parents=True)
        for name in ["add", "double"]:
            (folder / f"{name}.arn").write_bytes(Path(f"examples/maths/{name}.arn").read_bytes())
        self.src.write_text(Path("examples/cached.arn").read_text().replace("FILES maths", "FILES pkg.maths"))
        plan = self.cli("preview", self.src)
        self.assertIn("FILES PKG.MATHS", plan["files"]["main.arn"])
        self.assertIn("MATHS.TWICE(6)", plan["files"]["main.arn"])
        self.assertIn("PLUS(N, N)", plan["files"]["PKG/MATHS/double.arn"])
        self.assertIn("PLUS(A: int", plan["files"]["PKG/MATHS/add.arn"])
        self.assertEqual([m["from"] for m in plan["moves"]], ["pkg/maths", "pkg"])
        for move in plan["moves"]:
            self.assertNotEqual(move["via"].casefold(), move["from"].casefold())
        migrated = self.root.parent / "migrated"
        for name, data in plan["files"].items():
            path = migrated / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data.encode())
        after = self.cli("preview", self.src, "--against", migrated)
        self.assertEqual((after["moves"], after["files"]), ([], {}))

    def test_fail_closed(self):
        for bad in ["IT'S SHOWTIME\n    TALK TO THE HAND missing\n",
                    "IT'S SHOWTIME\n    STAY HERE _ = FETCH(X)\n",
                    "IT'S SHOWTIME\n    STAY HERE value = 1\n    TALK TO THE HAND _\n"]:
            self.src.write_text(bad)
            plan = self.cli("preview", self.src, status=1)
            self.assertTrue(plan["issues"])
            self.assertEqual(plan["files"], {})
        long = "aB" * 30
        self.src.write_text(f"IT'S SHOWTIME\n    STAY HERE {long} = 1\n    TALK TO THE HAND {long}\n")
        self.assertIn("length", [i["code"] for i in self.cli("check", self.src, status=1)["issues"]])

    def test_concrete_method_conflict(self):
        self.src.write_text("""TRUST ME Source
    LEARN IT WELL userId() int

TRUST ME Target
    LEARN IT WELL userID() int

WHAT'S IN THIS Device
    value: int

YOU ARE JOHN CONNOR Source for Device
    LEARN IT WELL userId() int
        TAKE IT BACK self.value

YOU ARE JOHN CONNOR Target for Device
    LEARN IT WELL userID() int
        TAKE IT BACK self.value + 1

IT'S SHOWTIME
    STAY HERE item = Device(value = 4)
    TALK TO THE HAND item.userId()
    TALK TO THE HAND item.userID()
""")
        plan = self.cli("preview", self.src, status=1)
        self.assertEqual([i["target"] for i in plan["issues"]], ["USER_ID"])
        self.assertEqual([s["start"] for s in plan["issues"][0]["sites"]],
                         [self.src.read_bytes().rindex(word) for word in (b"userId() int", b"userID() int")])
        self.assertFalse(plan["files"])

    def test_reserved_parent_module(self):
        folder = self.root / "repeat" / "maths"
        folder.mkdir(parents=True)
        for name in ["add", "double"]:
            (folder / f"{name}.arn").write_bytes(Path(f"examples/maths/{name}.arn").read_bytes())
        self.src.write_text(Path("examples/cached.arn").read_text().replace("FILES maths", "FILES repeat.maths"))
        issue, = self.cli("check", self.src, status=1)["issues"]
        self.assertEqual((issue["code"], issue["target"]), ("reserved", "REPEAT"))

    def test_user_variant_spelling_and_test_title(self):
        self.src.write_text("""WHAT THE HELL ARE YOU Result
    Read
    Other

COME OVER AND FIND OUT "Read Other"
    NO FEAR AFFIRMATIVE

IT'S SHOWTIME
    HOW DO I LOOK Result.Read
        Read
            TALK TO THE HAND 1
        Other
            TALK TO THE HAND 2
""")
        out = self.cli("preview", self.src)["files"]["main.arn"]
        self.assertIn('FIND OUT "Read Other"', out)
        self.assertIn("RESULT.READ\n        READ", out)

    def test_constant_and_collision(self):
        self.src.write_text("JUDGMENT DAY IS INEVITABLE USER_ID = 1\n\nIT'S SHOWTIME\n"
                            "    STAY HERE userId = 1\n    TALK TO THE HAND userId\n")
        issue, = self.cli("check", self.src, status=1)["issues"]
        self.assertEqual([s["name"] for s in issue["sites"]], ["USER_ID", "userId"])

    def test_no_new_ambiguity_for_qualified_methods(self):
        # Two explicitly qualified pick calls are already valid and continue
        # to select the same interface after both methods become PICK.
        self.src.write_text(Path("examples/selection.arn").read_text().replace("pair", "chosen"))
        result = self.cli("preview", self.src)["files"]["main.arn"]
        self.assertIn("FIRST.PICK(CHOSEN) + LAST.PICK(CHOSEN)", result)

    def test_expired_binding_does_not_conflict(self):
        self.src.write_text("""IT'S SHOWTIME
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE userID = 1
        TALK TO THE HAND userID
    STAY HERE userId = 2
    TALK TO THE HAND userId
""")
        result = self.cli("preview", self.src)["files"]["main.arn"]
        self.assertEqual(result.count("STAY HERE USER_ID"), 2)

    def test_existing_uppercase_and_digits(self):
        text = "JUDGMENT DAY IS INEVITABLE HTTP2URL = 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND 1\n"
        self.src.write_text(text)
        self.assertEqual(self.cli("preview", self.src)["files"], {})
        self.src.write_text(text.replace("TALK TO THE HAND 1", "STAY HERE item = 1\n    TALK TO THE HAND item"))
        preview = self.cli("preview", self.src)["files"]["main.arn"]
        self.assertIn("HTTP2URL = 1", preview)
        self.assertIn("HAND ITEM", preview)
