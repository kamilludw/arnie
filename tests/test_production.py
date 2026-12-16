"""Check the production queue through its explicit stability decision."""
import re
import unittest
from pathlib import Path

class Production(unittest.TestCase):
    def test_complete(self):
        rows=re.findall(r'^\| \[([0-9.]+)\]',Path('milestones/README.md').read_text(),re.M)
        self.assertEqual(rows[rows.index('0.26.0')+1:],[f'0.{i}.0' for i in range(27,100)]+['1.0.0'])
        for ver in rows[rows.index('0.26.0')+1:]:
            brief=Path('milestones',ver+'.md').read_text()
            for marker in ('Scope','First failing test','Evidence'):
                self.assertIn(marker,brief)
    def test_public_roadmap(self):
        text=Path('docs/production.md').read_text()
        for word in ('Go','0.26.0','1.0.0','compatibility','concurrency','profiling'):
            self.assertIn(word,text)
        self.assertIn('production.html',Path('docs/index.md').read_text())

    def test_pinned_macos(self):
        self.assertIn('runs-on: macos-15',Path('.github/workflows/bootstrap.yml').read_text())
