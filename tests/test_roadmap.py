"""A scheduled handoff needs an unbroken chain and concrete, linked briefs."""
import re
import unittest
from pathlib import Path

class Queue(unittest.TestCase):
    def test_queue(self):
        index = Path("milestones/README.md").read_text()
        rows = re.findall(r"^\| \[([0-9.]+)\]\(([^)]+)\) \| ([^|]+) \| ([0-9.]+) \|$", index, re.M)
        self.assertGreaterEqual(len(rows), 24)
        previous = "0.2.0"
        self.assertTrue({f"0.{i}.0" for i in range(3,27)} <= {r[0] for r in rows})
        for version, filename, title, base in rows:
            self.assertEqual((filename, base), (version+".md", previous))
            major, minor, patch = map(int, previous.split("."))
            if previous == "0.99.111":
                self.assertEqual(version, "1.0.0")
            else:
                self.assertIn(version, {f"{major}.{minor+1}.0", f"{major}.{minor}.{patch+1}"})
            brief = (Path("milestones")/filename).read_text()
            self.assertTrue(brief.startswith("# "+version+" · "+title))
            self.assertIn("Base "+previous+".", brief)
            self.assertIn("start", brief.lower().replace("first", "start"))
            previous = version

    def test_issue_priority(self):
        index = Path("milestones/README.md").read_text()
        expected = list(range(1, 112))
        self.assertEqual([int(n) for n in re.findall(r"^\| \[0\.99\.(\d+)\]", index, re.M)], [0] + expected)
        issues = set()
        for n in expected:
            brief = Path(f"milestones/0.99.{n}.md").read_text()
            links = re.findall(r"kamilludw/arnie/issues/(\d+)", brief)
            if n <= 102:
                self.assertTrue(links, n)
                issues.update(map(int, links))
            self.assertIn(f"/milestones/0.99.{n}.md)", Path("docs/issues.md").read_text())
        self.assertEqual(issues, set(range(1, 100)))
        self.assertIn("Base 0.99.111.", Path("milestones/1.0.0.md").read_text())

    def test_handoff(self):
        doc = Path("docs/roadmap.md").read_text()
        for word in ("0.15.0","0.23.0","0.24.0","0.25.0","0.26.0","stage 2","stage 3","rollback"):
            self.assertIn(word, doc.lower())
        self.assertIn("roadmap.html", Path("docs/index.md").read_text())
