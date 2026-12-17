"""Resolve draft constant names without treating their expressions as evaluated."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

CONST = "JUDGMENT DAY IS INEVITABLE "
ENTRY = "\nIT'S SHOWTIME\n    TALK TO THE HAND 42\n"
PUBLIC = "## Exported.\nTURN IT ON " + CONST
IMPORT = "I HAVE DETAILED FILES LIB\n"


class ConstantNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.scanner = Path(tmp.name, "scanner")
        cls.fallback = Path(tmp.name, "fallback")
        for tool, app in (("target", cls.scanner), ("target_c", cls.fallback)):
            subprocess.run(["python3", "-B", f"tools/{tool}.py", "-o", app], check=True, timeout=180)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name, "source tree")
        self.root.mkdir()
        self.src = self.root / "main.arn"

    def preview(self, *flags, status=0):
        def sources():
            return {p: p.read_bytes() for p in self.root.rglob("*.arn")}
        before = sources()
        result = subprocess.run(["python3", "-B", "tools/naming.py", "preview", self.src, *flags],
                                capture_output=True, timeout=30)
        self.assertEqual(sources(), before)
        self.assertEqual(result.returncode, status, (result.stderr, result.stdout[:400]))
        return json.loads(result.stdout)

    def error(self, app, code, path, word):
        start = path.read_bytes().rindex(word.encode())
        flags = ["--json"] if app == self.fallback else []
        r = subprocess.run([app, "check", self.src, *flags], capture_output=True, timeout=20)
        self.assertEqual((r.returncode, r.stdout), (1, b""))
        d = json.loads(r.stderr)
        self.assertEqual((d["code"], Path(d["file"]), d["start"], d["end"]),
                         (code, path, start, start + len(word)))
        emitted = subprocess.run([app, "emit-c", self.src], capture_output=True, timeout=20)
        self.assertEqual((emitted.returncode, emitted.stdout), (1, b""))
        self.assertIn(code.encode(), emitted.stderr)
        return d

    def test_preview_imported_links_and_choices(self):
        module = self.root / "lib" / "value.arn"
        module.parent.mkdir()
        module.write_text(PUBLIC + "userId = 41\n")
        text = ("# café\n" + IMPORT.replace("LIB", "lib") +
                CONST + "HTTP2URL = lib.userId\n" + CONST +
                'label = "raw userId {lib.userId} {HTTP2URL}"\n' + ENTRY).replace("\n", "\r\n")
        self.src.write_bytes(text.encode())
        start = module.read_bytes().index(b"userId")
        choices = self.root.parent / "choices.json"
        choices.write_text(json.dumps([dict(path="lib/value.arn", start=start, end=start+6, name="userId",
                                            target="ACCOUNT_ID", sha256=hashlib.sha256(module.read_bytes()).hexdigest())]))
        flags = ["--constants", "--choices", choices]
        plan = self.preview(*flags)
        rows = {r["definition"]["name"]: r for r in plan["constants"]}
        self.assertEqual(set(rows), {"HTTP2URL", "label", "userId"})
        self.assertEqual(rows["label"]["uses"], [])
        row = rows["userId"]
        self.assertEqual(row["target"], "ACCOUNT_ID")
        self.assertEqual(row["definition"], dict(path="lib/value.arn", start=start, end=start+6, name="userId"))
        self.assertEqual([site["start"] for site in row["uses"]],
                         [i+4 for i in range(len(text.encode())) if text.encode().startswith(b"lib.userId", i)])
        self.assertEqual(rows["HTTP2URL"]["target"], "HTTP2URL")
        self.assertEqual(len(rows["HTTP2URL"]["uses"]), 1)
        migrated = self.root.parent / "migrated"
        for name, data in plan["files"].items():
            out = migrated / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data.encode())
        self.assertIn('raw userId {LIB.ACCOUNT_ID} {HTTP2URL}', plan["files"]["main.arn"])
        subprocess.run([self.scanner, "check", migrated / "main.arn"], check=True)
        self.assertEqual(self.preview(*flags, "--against", migrated)["files"], {})

    def test_constant_call_is_not_a_constructor(self):
        module = self.root / "LIB" / "value.arn"
        module.parent.mkdir()
        module.write_text(PUBLIC + "LIMIT = 41\n")
        for prefix, ref in ((CONST + "LIMIT = 1\n", "LIMIT"), (IMPORT, "LIB.LIMIT")):
            for expr in (ref + "()", '"{' + ref + '(1)}"'):
                with self.subTest(expr=expr):
                    self.src.write_text(prefix + CONST + "NEXT = " + expr + "\n" + ENTRY)
                    self.error(self.scanner, "E019", self.src, "LIMIT")
        self.src.write_text(CONST + "limit = 1\n" + CONST + "next = limit()\n" + ENTRY)
        plan = self.preview(status=1)
        self.assertEqual(plan["files"], {})
        issue, = plan["issues"]
        self.assertEqual(issue["code"], "constant-call")
        self.assertEqual([s["start"] for s in issue["sites"]], [27, self.src.read_bytes().rindex(b"limit")])

    def test_collisions_privacy_and_runtime(self):
        self.src.write_text(CONST + "USER_ID = 41\n" + CONST + "userId = USER_ID\n" + ENTRY)
        plan = self.preview("--constants", status=1)
        self.assertEqual((plan["files"], plan["moves"]), ({}, []))
        self.assertEqual([s["name"] for s in plan["issues"][0]["sites"]], ["USER_ID", "userId"])
        self.src.write_text(CONST + "USER_ID = 1\n" + CONST + "USER_ID = 2\n" + ENTRY)
        d = self.error(self.scanner, "E009", self.src, "USER_ID")
        self.assertEqual(d["related"][0]["start"], 27)
        module = self.root / "LIB" / "value.arn"
        module.parent.mkdir()
        module.write_text(CONST + "LIMIT = 41\n")
        self.src.write_text(IMPORT + CONST + "NEXT = LIB.LIMIT\n" + ENTRY)
        self.error(self.scanner, "E007", self.src, "LIMIT")
        for expr in ("LIMIT", '"{LIMIT}"'):
            self.src.write_text(CONST + "LIMIT = 41\n" + ENTRY.replace("42", expr))
            self.error(self.scanner, "E007", self.src, "LIMIT")
            self.assertFalse(self.preview(status=1)["files"])

    def test_handwritten_boundary(self):
        for prefix in (CONST, PUBLIC):
            for word, expr, code in (("oldName", "1", "E004"), ("HTTP2URL", "42", "E003"),
                                     ("LIMIT", '1 + "x"', "E003")):
                with self.subTest(prefix=prefix, word=word):
                    self.src.write_text(prefix + word + " = " + expr + "\n" + ENTRY)
                    d = self.error(self.fallback, code, self.src, word)
                    if code == "E003":
                        self.assertIn("unsupported", d["message"])

    def test_no_member_inference_from_unchecked_initializers(self):
        record = "WHAT'S IN THIS Item\n    orderId: int\n\n"
        for form in ("LIMIT.orderId", "(LIMIT).orderId", ' "raw {LIMIT.orderId}"'):
            with self.subTest(form=form):
                self.src.write_text(record + CONST + "LIMIT = 41\n" + CONST + "COPY = " + form + "\n" + ENTRY)
                plan = self.preview("--members", "--constants", status=1)
                self.assertEqual((plan["members"], plan["files"], plan["moves"]), ([], {}, []))
                issue, = plan["issues"]
                self.assertEqual(issue["code"], "unsupported")
                self.assertEqual(issue["sites"][0]["start"], self.src.read_bytes().rindex(b"orderId"))
        self.src.write_text(record + CONST + "SAMPLE = Item(orderId = 42)\n" + ENTRY)
        plan = self.preview("--members", "--constants")
        member, = plan["members"]
        self.assertEqual((member["owner"], member["definition"]["name"]), ("Item", "orderId"))
        self.assertIn("ITEM(ORDER_ID = 42)", plan["files"]["main.arn"])

    def test_private_preview_keeps_host_uses_separate(self):
        self.src.write_text(CONST + "LIMIT = 1\n" + CONST + "SIZE = LIMIT\n" +
                            "\nIT'S SHOWTIME\n    TALK TO THE HAND driverMark(1)\n")
        self.assertFalse(self.preview("--constants", status=1)["files"])
        plan = self.preview("--driver", "--constants")
        self.assertEqual([r["target"] for r in plan["constants"]], ["LIMIT", "SIZE"])
        self.assertEqual([len(r["uses"]) for r in plan["constants"]], [1, 0])
        self.assertEqual(plan["files"], {})
