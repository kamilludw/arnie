"""Public documentation must describe a build a reader can actually run."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

class Documentation(unittest.TestCase):
    def test_vocabulary(self):
        grammar = Path("docs/grammar.ebnf").read_text()
        table = Path("docs/keywords.md").read_text()
        entries = json.loads(Path("docs/keywords.json").read_text())
        self.assertEqual(len({entry["keyword"] for entry in entries}), 30)
        for entry in entries:
            key = entry["keyword"]
            self.assertIn('"'+key+'"', grammar)
            self.assertIn('`'+key+'`', table)

    def test_identifier_conventions(self):
        grammar = Path("docs/grammar.ebnf").read_text()
        spec = Path("docs/spec.md").read_text()
        with self.subTest(section="nominal grammar"):
            self.assertRegex(grammar, r"(?m)^recordName\s*=\s*upperName\s*\|\s*legacyNominal\s*;")
        for file in ("docs/grammar.ebnf", "docs/spec.md"):
            for line in Path(file).read_text().splitlines():
                if "PascalCase" in line or "lowerCamelCase" in line:
                    with self.subTest(file=file, line=line):
                        self.assertIn("legacy", line.lower())
        for example in ("DELIVERY.PENDING", "READER.READ(CURRENT_METER, 2)"):
            with self.subTest(example=example):
                self.assertIn(example, spec)
        for file in ("README.md", "docs/guide.md", "docs/spec.md"):
            for line in Path(file).read_text().splitlines():
                if re.search(r"(?:STAY HERE|LIQUID METAL|LEARN IT WELL) [a-z]\w*\s*[:=,(]", line):
                    self.fail(f"{file} contains a legacy declaration: {line}")

    def test_guide(self):
        text = Path("docs/guide.md").read_text()
        snippets = re.findall(r"^```text\n(.*?)^```", text, re.M | re.S)
        self.assertGreaterEqual(len(snippets), 2)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "guide.arn"
            for snippet in snippets:
                source.write_text(snippet)
                subprocess.run(["build/arnie","fmt",str(source),"--check"],check=True)
                subprocess.run(["build/arnie","run",str(source)],check=True,timeout=20)

    def test_golden_examples(self):
        for file in sorted(Path("examples").glob("*.arn")):
            with self.subTest(file=file):
                expected = Path("tests/output", file.stem+".txt").read_bytes()
                got = subprocess.check_output(["build/arnie","run",str(file)],timeout=20)
                self.assertEqual(got,expected)

    def test_history_is_discoverable(self):
        self.assertIn("history.html", Path("docs/_layouts/default.html").read_text())
        self.assertIn("docs/history.md", Path("README.md").read_text())

if __name__ == "__main__":
    unittest.main()
