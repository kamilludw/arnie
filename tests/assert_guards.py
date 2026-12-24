"""Short-circuit assertions on guarded multi-result calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
case = '''COME OVER AND FIND OUT "guard"
    STAY HERE PATH, ERR = ioRel("a", "a")
    NO FEAR '''
guard = 'ERR == NO CHANCE && PATH == "."'


class Guards(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "main.arn"

    def invoke(self, source, command, flag, status=0):
        self.path.write_text(source)
        result = subprocess.run([compiler, command, self.path, flag],
                                capture_output=True, text=True, timeout=15, cwd=self.path.parent)
        self.assertEqual(result.returncode, status, result)
        return result

    def test_paths(self):
        program = '''DO IT LEARN IT WELL SEEN(P: string) bool
    TALK TO THE HAND P
    TAKE IT BACK P == "."

COME OVER AND FIND OUT "mixed roots"
    STAY HERE P, E = ioRel("/", "a")
    NO FEAR E == NO CHANCE && SEEN(P)

COME OVER AND FIND OUT "empty paths"
    STAY HERE P, E = ioRel("", "")
    NO FEAR !(E != NO CHANCE) && SEEN(P)
'''
        result = self.invoke(program, "test", "--json", 1)
        self.assertEqual(result.stderr, "")
        failed, passed = json.loads(result.stdout)["tests"]
        self.assertFalse(failed["passed"])
        self.assertEqual((failed["output"], failed["line"]), ("", 7))
        self.assertEqual(failed["message"], "expected AFFIRMATIVE, received NEGATIVE")
        self.assertEqual(passed, dict(name="empty paths", passed=True, output=".\n"))

    def test_chain(self):
        source = case + guard + ' && PATH != "" && AFFIRMATIVE\n'
        self.assertEqual(json.loads(self.invoke(source, "test", "--json").stdout)["passed"], 1)
        chain = """COME OVER AND FIND OUT "content"
    STAY HERE CONTENT, PROBLEM = ioRead("sample")
    NO FEAR PROBLEM == NO CHANCE && bytes.length(CONTENT) > 0 && bytes.length(CONTENT) < 100
"""
        (self.path.parent / "sample").write_bytes(b"x" * 99)
        self.assertEqual(json.loads(self.invoke(chain, "test", "--json").stdout)["passed"], 1)

    def test_chain_boundaries(self):
        for source in [
            case + guard + ' && AFFIRMATIVE || PATH == "."',
            case.replace("NO FEAR ", "STAY HERE OK = ") + guard + ' && PATH == "."\n    NO FEAR OK',
            case + guard + ' && PATH != ""\n    NO FEAR PATH == "."',
        ]:
            with self.subTest(source=source):
                error = self.invoke(source + "\n", "check", "--json", 1)
                self.assertEqual(json.loads(error.stderr)["code"], "E010")

    def test_format(self):
        source = case + '(NO CHANCE == ERR) && (PATH == "." && PATH != "")\n'
        formatted = self.invoke(source.replace(" && ", "&&"), "fmt", "--stdout").stdout
        self.assertEqual(formatted, source)
        self.assertEqual(self.invoke(formatted, "fmt", "--stdout").stdout, formatted)
        self.assertEqual(json.loads(self.invoke(formatted, "test", "--json").stdout)["passed"], 1)

    def test_unsafe_reads(self):
        for expression in [
            'PATH == "." && ERR == NO CHANCE',
            'ERR == NO CHANCE || PATH == "."',
            'ERR != NO CHANCE && PATH == "."',
            guard + '\n    NO FEAR PATH == "."',
            '(' + guard + ') || PATH == "."',
        ]:
            with self.subTest(expression=expression):
                source = case + expression + "\n"
                error = json.loads(self.invoke(source, "check", "--json", 1).stderr)
                self.assertEqual(error["code"], "E010")
                self.assertEqual(error["start"], source.rindex("PATH"))
                self.assertEqual(error["end"], error["start"] + 4)
                self.assertEqual([source[r["start"]:r["end"]] for r in error["related"]],
                                 ["ERR", 'ioRel("a", "a")'])

    def test_obligations(self):
        for expression, code in [
            ('AFFIRMATIVE || (' + guard + ')', "E020"),
            ('ERR == NO CHANCE && PATH', "E010"),
            ('ERR == NO CHANCE && path == "."', "E004"),
            ('ERR == NO CHANCE &&', "E004"),
        ]:
            with self.subTest(expression=expression):
                error = self.invoke(case + expression + "\n", "check", "--json", 1)
                self.assertEqual(json.loads(error.stderr)["code"], code)


if __name__ == "__main__":
    unittest.main()
