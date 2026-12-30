"""Check the production queue through its explicit stability decision."""
import re
import unittest
from pathlib import Path

class Production(unittest.TestCase):
    def test_complete(self):
        rows=re.findall(r'^\| \[([0-9.]+)\]',Path('milestones/README.md').read_text(),re.M)
        planned=rows[rows.index('0.26.0')+1:]
        self.assertEqual([v for v in planned if v.endswith('.0')],[f'0.{i}.0' for i in range(27,100)]+['1.0.0'])
        self.assertEqual(planned,[f'0.{i}.{patch}' for i in range(27,100)
                                  for patch in range(3 if 76<=i<=95 else 1)]+
                         [f'0.99.{i}' for i in range(1,130)]+['1.0.0'])
        for ver in rows[rows.index('0.26.0')+1:]:
            brief=Path('milestones',ver+'.md').read_text()
            for marker in ('Scope','First failing test','Evidence'):
                self.assertIn(marker,brief)
    def test_issue_coverage(self):
        page = Path('docs/issues.md').read_text()
        index = Path('milestones/README.md').read_text()
        self.assertEqual(index.count('| ['), 307)
        self.assertIn('issues.html', Path('docs/roadmap.md').read_text())
        self.assertIn('issues.html', Path('docs/index.md').read_text())
        issues = [7, 12, 2, 3, 1, 5, 6, 4, 26, 27, 25, 8, 9, 10, 11, 56, 57, 58, 28, 92,
                  15, 16, 18, 19, 20, 21, 13, 14, 24, 23, 22, 17, 17, 17, 17,
                  48, 46, 36, 45, 52, 54, 44, 43, 40, 37, 51, 29, 30, 31, 50,
                  32, 33, 39, 38, 34, 35, 55, 53, 41, 49, 42, 47] + list(range(59, 92)) + list(range(93, 110)) + [15]
        self.assertEqual(set(issues), set(range(1, 110)))
        for n in range(1, 130):
            version = f'0.99.{n}'
            brief = Path('milestones', version + '.md').read_text()
            self.assertIn(f'milestones/{version}.md)', page)
            self.assertIn('C checker', brief)
            self.assertIn('bootstrap', brief)
            if n <= len(issues):
                link = f'https://github.com/kamilludw/arnie/issues/{issues[n-1]})'
                self.assertIn(link, brief)
                row = next(r for r in page.splitlines() if r.startswith(f"| [{version}]"))
                self.assertIn(link, row)
                self.assertIn(link, page)

    def test_library_plan(self):
        self.assertIn('href="./stdlib.html"',Path('docs/_layouts/default.html').read_text())
        plan=Path('docs/stdlib.md').read_text()
        self.assertIn('compatible follow-up features',Path('docs/history.md').read_text().split('## ')[0])
        self.assertIn('307 briefs',Path('docs/production.md').read_text())
        for name in ('index','production','roadmap'):
            self.assertIn('stdlib.html',Path('docs',name+'.md').read_text())
        for minor in range(76,96):
            for patch in (1,2):
                ver=f'0.{minor}.{patch}'
                brief=Path('milestones',ver+'.md').read_text()
                self.assertIn('https://pkg.go.dev/',brief)
                self.assertIn('acceptance',brief)
                self.assertIn('milestones/'+ver+'.md)',plan)
    def test_public_roadmap(self):
        text=Path('docs/production.md').read_text()
        for word in ('Go','0.26.0','1.0.0','compatibility','concurrency','profiling'):
            self.assertIn(word,text)
        self.assertIn('production.html',Path('docs/index.md').read_text())

    def test_pinned_macos(self):
        self.assertIn('runs-on: macos-15',Path('.github/workflows/bootstrap.yml').read_text())
