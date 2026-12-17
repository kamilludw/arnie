"""Proposed spellings attach to original declarations, never global text."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

PROGRAM = """LEARN IT WELL keep(userID: int) int
    TAKE IT BACK userID

IT'S SHOWTIME
    STAY HERE userId = 1
    STAY HERE userID = 2
    TALK TO THE HAND "userID {userId} {keep(userID)}" # userID
"""


def choice(path, name, target, start=None):
    data = path.read_bytes()
    if start is None:
        start = data.index(name.encode())
    return dict(path=path.name, start=start, end=start+len(name), name=name,
                sha256=hashlib.sha256(data).hexdigest(), target=target)


class NamingChoices(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "main.arn"
        self.source.write_bytes(PROGRAM.replace("\n", "\r\n").encode())
        self.picked = choice(self.source, "userID", "ACCOUNT_ID",
                             self.source.read_bytes().index(b"userID = 2"))

    def invoke(self, choices, *args, status=0):
        plan = self.root / "choices.json"
        plan.write_text(json.dumps(choices))
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        result = subprocess.run(["python3", "-B", "tools/naming.py", "preview", self.source,
                                 "--choices", plan, *args], capture_output=True, timeout=30)
        self.assertEqual(before, snapshot())
        self.assertEqual(result.returncode, status, (result.stdout[:300], result.stderr))
        report = json.loads(result.stdout)
        if status:
            self.assertTrue(report["issues"])
            self.assertEqual((report["files"], report["moves"]), ({}, []))
        return report

    def test_exact_declaration_and_second_preview(self):
        report = self.invoke([self.picked])
        text = report["files"][self.source.name]
        self.assertIn("KEEP(USER_ID: int) int\r\n    TAKE IT BACK USER_ID", text)
        self.assertIn("HERE USER_ID = 1\r\n    STAY HERE ACCOUNT_ID = 2", text)
        self.assertIn('"userID {USER_ID} {KEEP(ACCOUNT_ID)}" # userID', text)
        other = self.root / "copy"
        other.mkdir()
        (other / self.source.name).write_bytes(text.encode())
        second = self.invoke([self.picked], "--against", other)
        self.assertEqual((second["files"], second["moves"]), ({}, []))

    def test_stale_or_non_declaration(self):
        for bad in [dict(path="../main.arn"), dict(start=self.picked["start"]+1),
                    dict(end=self.picked["end"]-1), dict(name="userId"),
                    dict(sha256="0"*64), dict(start=False)]:
            with self.subTest(bad=bad):
                self.invoke([dict(self.picked, **bad)], status=1)
        use = self.source.read_bytes().index(b"userId}")
        self.invoke([self.picked, choice(self.source, "userId", "WRONG", use)], status=1)
        self.source.write_bytes(self.source.read_bytes().replace(b"= 1", b"= 3"))
        self.invoke([self.picked], status=1)

    def test_duplicate_targets_and_bad_choices(self):
        duplicate = choice(self.source, "userId", self.picked["target"])
        report = self.invoke([self.picked, duplicate], status=1)
        issue, = report["issues"]
        self.assertEqual(issue["code"], "collision")
        self.assertEqual([site["name"] for site in issue["sites"]], ["userId", "userID"])
        for bad in ["REPEAT", "Bad", "LONG__NAME", "_", "A"*64]:
            self.invoke([dict(self.picked, target=bad)], status=1)
        self.invoke([self.picked, self.picked], status=1)
        self.invoke([self.picked, dict(self.picked, target="OTHER_ID")], status=1)

    def test_fields_and_foreign_declarations(self):
        folder = self.root / "model"
        folder.mkdir()
        module = folder / "data.arn"
        module.write_text("""## Two identifiers.
TURN IT ON WHAT'S IN THIS Entry
    userID: int
    userId: int
""")
        self.source.write_text("""I HAVE DETAILED FILES model

IT'S SHOWTIME
    STAY HERE row = model.Entry(userID = 1, userId = 2)
    TALK TO THE HAND "{row.userID} {row.userId}"
""")
        field = dict(choice(module, "userID", "RECORD_ID"), path="model/data.arn")
        nominal = dict(choice(module, "Entry", "ROW_DATA"), path="model/data.arn")
        out = self.invoke([field, nominal])["files"]
        self.assertIn("ROW_DATA\n    RECORD_ID: int\n    USER_ID: int", out["MODEL/data.arn"])
        self.assertIn("MODEL.ROW_DATA(RECORD_ID = 1, USER_ID = 2)", out["main.arn"])
        self.assertIn("{ROW.RECORD_ID} {ROW.USER_ID}", out["main.arn"])

    def test_private_host_not_a_choice(self):
        self.source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND driverMark(1)\n")
        self.invoke([choice(self.source, "driverMark", "MARK")], "--driver", status=1)

    def test_method_choices_are_atomic_across_contracts(self):
        data = Path("examples/interfaces.arn").read_bytes().replace(b"meter", b"device")
        self.source.write_bytes(data)
        contract = choice(self.source, "read", "READ_AT")
        implementation = choice(self.source, "read", "READ_AT", data.index(b"read(n"))
        self.invoke([contract], status=1)
        self.invoke([implementation], status=1)
        self.invoke([contract, dict(implementation, target="FETCH_AT")], status=1)
        result = self.invoke([contract, implementation])["files"][self.source.name]
        self.assertEqual(result.count("READ_AT("), 5)
        self.assertIn("READER.READ_AT(DEVICE, 2)", result)
        self.assertIn("DEVICE.READ_AT(2)", result)
        self.assertIn("SOURCE.READ_AT(2)", result)
