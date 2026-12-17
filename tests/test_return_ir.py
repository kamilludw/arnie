"""Check direct recursion, result consumption and project diagnostics."""
import subprocess
import tempfile
import unittest
from pathlib import Path

PAIR = """LEARN IT WELL cycle(n: int, text: string) (string, int)
    WHAT IF THIS IS A DREAM n > 0
        TAKE IT BACK ((cycle(n - 1, text)))
    TAKE IT BACK text, n

"""
MAIN = "IT'S SHOWTIME\n    "
RUN = MAIN + """STAY HERE name, count = cycle(1000000, string.concat("a", "b"))
    TALK TO THE HAND name
    TALK TO THE HAND count
"""


class ReturnIR(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, "returns.arn")

    def invoke(self, action, *options, binary="arnie", status=0):
        p = subprocess.run(["build/" + binary, action, self.path, *options],
                           capture_output=True, timeout=20)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertFalse(p.stdout if status else p.stderr)
        return p.stderr if status else p.stdout

    def compare(self, source):
        self.path.write_bytes(source.replace("\n", "\r\n").encode())
        for flags in [(), ("--json",)]:
            with self.subTest(source=source, flags=flags):
                self.assertEqual(self.invoke("check", *flags, status=1),
                                 self.invoke("check", *flags, binary="mixed", status=1))

    def test_self_tail(self):
        for parens in [0, 1, 2]:
            with self.subTest(parens=parens):
                call = "cycle(n - 1, text)"
                self.path.write_text(PAIR.replace("((" + call + "))",
                                                  "(" * parens + call + ")" * parens) + RUN)
                self.assertEqual(self.invoke("fmt", "--check"), b"")
                self.assertIn(b"goto restart;", self.invoke("emit-c"))
                self.assertEqual(self.invoke("run"), b"ab\n0\n")

    def test_non_self_and_bad_arguments(self):
        for call in ["other(n - 1, text)", "cycle(text, n)", "cycle(n)"]:
            with self.subTest(call=call):
                other = PAIR.replace("cycle", "other").replace("((other(n - 1, text)))", "text, n")
                self.path.write_text(other + PAIR.replace("cycle(n - 1, text)", call) + RUN)
                self.invoke("check", status=1)
                self.invoke("emit-c", status=1)

    def test_declared_returns_and_effects(self):
        for header, body in [
            ("", "WHAT IF THIS IS A DREAM AFFIRMATIVE\n        TAKE IT BACK 1"),
            ("DO IT ", "TAKE IT BACK 1"), ("DO IT ", "TAKE IT BACK fn()")]:
            self.compare(header + "LEARN IT WELL fn() int\n    " + body + "\n" + MAIN +
                         "TALK TO THE HAND 1\n")

    def test_first_invalid_operand(self):
        for expression in ["AFFIRMATIVE + 1", "NEGATIVE + AFFIRMATIVE", "AFFIRMATIVE * 1"]:
            self.compare(MAIN + "TALK TO THE HAND " + expression + "\n")

    def test_result_counts(self):
        pair = PAIR.replace("((cycle(n - 1, text)))", "text, n")
        for binding in ["", "STAY HERE _ = ", "STAY HERE _, _, _ = "]:
            self.compare(pair + MAIN + binding + 'cycle(1, "x")\n')
