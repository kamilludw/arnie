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
        for i, (version, filename, title, base) in enumerate(rows, 3):
            self.assertEqual((version, filename, base), (f"0.{i}.0", version+".md", previous))
            brief = (Path("milestones")/filename).read_text()
            self.assertTrue(brief.startswith("# "+version+" · "+title))
            self.assertIn("Base "+previous+".", brief)
            self.assertIn("start", brief.lower().replace("first", "start"))
            previous = version

    def test_handoff(self):
        doc = Path("docs/roadmap.md").read_text()
        for word in ("0.15.0","0.23.0","0.24.0","0.25.0","0.26.0","stage 2","stage 3","rollback"):
            self.assertIn(word, doc.lower())
        self.assertIn("roadmap.html", Path("docs/index.md").read_text())
