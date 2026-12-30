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
            if previous == "0.99.129":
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
        expected = list(range(1, 130))
        self.assertEqual([int(n) for n in re.findall(r"^\| \[0\.99\.(\d+)\]", index, re.M)], [0] + expected)
        issues = set()
        for n in expected:
            brief = Path(f"milestones/0.99.{n}.md").read_text()
            links = re.findall(r"kamilludw/arnie/issues/(\d+)", brief)
            if n <= 113:
                self.assertTrue(links, n)
                issues.update(map(int, links))
            self.assertIn(f"/milestones/0.99.{n}.md)", Path("docs/issues.md").read_text())
        self.assertEqual(issues, set(range(1, 110)))
        self.assertIn("Base 0.99.129.", Path("milestones/1.0.0.md").read_text())

    def test_followups(self):
        page = Path("docs/issues.md").read_text()
        for n, title in [(113, "Strict SQLite pools"), (114, "Independent diagnostics"),
                         (122, "Conformance coverage expansion"), (123, "Prefixed map keys"),
                         (124, "Shortest decimal conversion"), (125, "ASCII casing allocations"),
                         (126, "Unicode table footprint"), (127, "SQLite lease queue scaling"),
                         (128, "Deadline failure diagnostics"), (129, "Literal iteration verification")]:
            row = next((r for r in page.splitlines() if r.startswith(f"| [0.99.{n}]")), "")
            self.assertIn(f"**{title}**", row)
            self.assertTrue(Path(f"milestones/0.99.{n}.md").read_text().startswith(f"# 0.99.{n} · {title}"))
        for name in ("index", "roadmap"):
            self.assertIn("129 milestones", Path(f"docs/{name}.md").read_text())

    def test_handoff(self):
        doc = Path("docs/roadmap.md").read_text()
        for word in ("0.15.0","0.23.0","0.24.0","0.25.0","0.26.0","stage 2","stage 3","rollback"):
            self.assertIn(word, doc.lower())
        self.assertIn("roadmap.html", Path("docs/index.md").read_text())
