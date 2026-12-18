"""Migrate every text fence without changing the published legacy guide."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from rehearsal import snapshot


GUIDE = Path("docs/guide.md")
REVIEW = Path("tools/guide-choices.json")


def snippets():
    return re.findall(rb"^\x60\x60\x60text\n(.*?)^\x60\x60\x60", GUIDE.read_bytes(), re.M | re.S)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class GuideRehearsal(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", "tools/rehearse.py", "--guide", *args],
                              capture_output=True, timeout=240)

    def test_review_required(self):
        original = GUIDE.read_bytes()
        programs = snippets()
        blocked = self.invoke()
        self.assertEqual((blocked.returncode, blocked.stderr), (1, b""))
        report = json.loads(blocked.stdout)
        self.assertEqual(len(report["blocked"]), 12)
        self.assertEqual(report["staged"], 0)
        self.assertEqual(len({row["program"] for row in report["blocked"]}), 12)
        self.assertEqual(sum(len(row["additional"]) for row in report["blocked"]), 1)
        for item in report["blocked"]:
            body = programs[item["program"] - 1]
            self.assertEqual(item["sha256"], digest(body))
            self.assertEqual(item["code"], "collision")
            self.assertEqual(len(item["sites"]), 2)
            for issue in item["additional"]:
                self.assertEqual(issue["code"], "collision")
                self.assertEqual(len(issue["sites"]), 2)
                for site in issue["sites"]:
                    self.assertEqual(body[site["start"]:site["end"]], site["name"].encode())
            for site in item["sites"]:
                self.assertEqual(body[site["start"]:site["end"]], site["name"].encode())
        with tempfile.TemporaryDirectory() as tmp:
            choice = Path(tmp, "choice.json")
            manifest = Path(tmp, "reviews.json")
            manifest.write_text(json.dumps([choice.name]))
            rows = json.loads(Path("tools/example-names.json").read_bytes())
            for key, value in (("start", 0), ("sha256", "0" * 64)):
                choice.write_text(json.dumps([{**rows[0], key: value}]))
                failed = self.invoke("--choices", manifest)
                self.assertEqual(failed.returncode, 2)
                self.assertIn(b"stale", failed.stderr)
                self.assertFalse(failed.stdout)
        self.assertEqual(GUIDE.read_bytes(), original)

    def test_programs(self):
        programs = snippets()
        self.assertEqual(len(programs), 87)
        inputs = [Path(name) for name in ("docs", "examples", "tools/example-choices", "seed", "src")]
        before = [snapshot(root) for root in inputs]
        reviews = REVIEW.read_bytes()
        p = self.invoke("--choices", REVIEW)
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        report = json.loads(p.stdout)
        modules = report["modules"]
        bodies = re.findall(rb"^\x60\x60\x60arnie\n(.*?)^\x60\x60\x60", GUIDE.read_bytes(), re.M | re.S)
        entries = ["cached.arn", "manifest.arn", "parallel.arn", "modules.arn"]
        files = [*entries, "maths/double.arn"]
        self.assertEqual(bodies, [(Path("examples") / name).read_bytes() for name in files])
        self.assertEqual(modules["sources"], {name: digest(data) for name, data in zip(files, bodies)})
        self.assertEqual(modules["outputs"], dict(zip(entries, map(digest, (b"12\n", b"24\n", b"26\n", b"42\n")))))
        self.assertEqual(modules["paths"], sorted([*entries, "MATHS/add.arn", "MATHS/double.arn"]))
        self.assertEqual(modules["moves"], [{"from": "maths", "via": ".arnie-move-maths", "to": "MATHS"}])
        self.assertEqual(modules["repeat_previews"], 4)
        self.assertEqual(modules["wrong_case"], ["E007"] * 4)
        self.assertEqual(modules["canonical"], 12)
        self.assertEqual(report["reviews"], 12)
        self.assertEqual(report["choices"], 13)
        self.assertEqual(report["changed"], 84)
        for key in ("staged", "legacy_runs", "uppercase_runs", "repeat_previews"):
            self.assertEqual(report[key], len(programs))
        self.assertEqual([digest(body) for body in programs], report["sources"])
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "original.arn")
            outputs = []
            for body in programs:
                src.write_bytes(body)
                outputs.append(digest(subprocess.check_output(["build/arnie", "run", src], input=b"")))
        self.assertEqual(outputs, report["outputs"])
        self.assertEqual(reviews, REVIEW.read_bytes())
        self.assertEqual(before, [snapshot(root) for root in inputs])
