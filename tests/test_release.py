"""Exercise policy failures as well as the happy path."""
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from release import version, notes, validate_history, check_commits, check_replay

class ReleasePolicy(unittest.TestCase):
    def test_version(self):
        self.assertEqual(version("0.3.0\n"), (0, 3, 0))
        for bad in ("v1.0.0", "1.0", "0.03.0", "0.3.0\nother", "../0.3.0", "1.0.0-alpha"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                version(bad)

    def test_notes_are_scoped(self):
        text = "# History\n## 0.3.0 · Records\n\nNew\n\n## 0.2.0 · Calls\nOld\n"
        self.assertEqual(notes(text, "0.3.0"), "New")
        self.assertEqual(notes(text, "0.2.0"), "Old")
        for bad in (text + text, "## 0.3.0 · A\n", "## 0.2.0 · B\nOld"):
            with self.assertRaises(ValueError):
                notes(bad, "0.3.0")

    def test_history(self):
        text = "## 0.3.0 · Records\nNew\n## 0.2.0 · Calls\nOld"
        validate_history(text, "0.3.0")
        for bad in (text+text, text.replace("0.2.0","0.4.0"), text.replace("0.3.0","0.2.1")):
            with self.assertRaises(ValueError):
                validate_history(bad, "0.3.0")

    def test_test_first(self):
        red = {"tests/milestones/0.3.0.sh"}
        code = {"src/arnie.c"}
        docs = {"docs/guide.md", "docs/history.md", "VERSION"}
        check_commits([red, code, docs], "0.3.0")
        for bad in ([code, red, docs], [red|code, docs], [red,code], [red,docs],
                    [red, code, red, docs], [red, code, docs-{"docs/guide.md"}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check_commits(bad, "0.3.0")

    def test_replay_requires_specific_failure(self):
        check_replay(1, "RED: missing feature\n", 0)
        for bad in ((0,"RED: passed",0), (127,"RED: no shell",0), (1,"",0),
                    (1,"syntax error",0), (1,"RED: bad",1)):
            with self.assertRaises(ValueError):
                check_replay(*bad)

if __name__ == "__main__":
    unittest.main()
