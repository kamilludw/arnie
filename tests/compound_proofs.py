"""Native optional guards across logical operators and control flow."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
entry = """IT'S SHOWTIME
    LIQUID METAL A: int? = 6
    STAY HERE B: int? = 7
"""
both = "A != NO CHANCE && B != NO CHANCE"
missing = "A == NO CHANCE || NO CHANCE == B"
branch = "    WHAT IF THIS IS A DREAM "
output = "        TALK TO THE HAND A * B\n"


class CompoundProofs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "main.arn"

    def command(self, *args, status=0):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, status, result)
        if status == 0:
            self.assertEqual(result.stderr, "")
        return result

    def execute(self, source, expected):
        self.path.write_text(source)
        self.assertEqual(self.command(compiler, "run", self.path).stdout, expected)

    def reject(self, source, token, code="E010"):
        self.path.write_text(source)
        result = self.command(compiler, "check", self.path, "--json", status=1)
        error = json.loads(result.stderr)
        self.assertEqual(error["code"], code, error)
        self.assertEqual(source[error["start"]:error["end"]], token, error)
        return error["related"]

    def test_paths(self):
        self.execute("""LEARN IT WELL PRODUCT(A: int?, B: int?) int
    WHAT IF THIS IS A DREAM A == NO CHANCE || NO CHANCE == B || B == 0
        TAKE IT BACK -1
    TAKE IT BACK A * B

IT'S SHOWTIME
    TALK TO THE HAND PRODUCT(6, 7)
    TALK TO THE HAND PRODUCT(NO CHANCE, 7)
    TALK TO THE HAND PRODUCT(6, NO CHANCE)
    TALK TO THE HAND PRODUCT(6, 0)
""", "42\n-1\n-1\n-1\n")
        self.execute(entry + f"""{branch}!({missing}) && (A == 6 || B == 0)
{output}{branch}!({both})
        TALK TO THE HAND 0
    I GUESS NOT
{output}    REPEAT {both} && A > 0
{output}        A = NO CHANCE
""", "42\n" * 3)

    def test_order_and_cleanup(self):
        program = """DO IT LEARN IT WELL SEEN(S: string) bool
    TALK TO THE HAND S
    TAKE IT BACK AFFIRMATIVE

DO IT LEARN IT WELL SHOW(A: string?, B: string?) void
    WHAT IF THIS IS A DREAM A != NO CHANCE && SEEN(A) && B != NO CHANCE && SEEN(string.concat(A, B))
        TALK TO THE HAND B
    TALK TO THE HAND A == NO CHANCE || B == NO CHANCE || SEEN(string.concat(B, A))
    TAKE IT BACK

IT'S SHOWTIME
    SHOW(NO CHANCE, "z")
    SHOW("x", NO CHANCE)
    SHOW("a", "b")
"""
        self.path.write_text(program.replace(" && ", "&&"))
        formatted = self.command(compiler, "fmt", self.path, "--stdout").stdout
        self.assertEqual(formatted, program)
        self.path.write_text(formatted)
        self.command(compiler, "fmt", self.path, "--check")
        generated = self.command(compiler, "emit-c", self.path).stdout
        (self.root / "main.c").write_text(generated)
        self.command("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                     "-fno-sanitize-recover=all", "main.c", "-o", "main")
        result = subprocess.run(["./main"], cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout),
                         (0, "AFFIRMATIVE\nx\nAFFIRMATIVE\na\nab\nb\nba\nAFFIRMATIVE\n"), result)
        self.assertRegex(result.stderr, r"^ARC allocations=[1-9][0-9]* live=0 live_bytes=0 [^\n]+\n$")

    def test_unsafe(self):
        for condition, token in [
            ("A != NO CHANCE || B != NO CHANCE", "A"),
            ("A != NO CHANCE && (B != NO CHANCE || AFFIRMATIVE)", "B"),
            ("A != NO CHANCE && B != NO CHANCE || NEGATIVE", "A"),
            ("!(A == NO CHANCE && B == NO CHANCE)", "A"),
            ("A > 0 && " + both, "A"),
            ("A != NO CHANCE && B > 0 && B != NO CHANCE", "B"),
            ("A == NO CHANCE && A > 0", "A"),
            ("A != NO CHANCE || A > 0", "A"),
        ]:
            with self.subTest(condition=condition):
                self.reject(entry + branch + condition + "\n" + output, token)
        self.reject(entry + f"    STAY HERE OK = {both}\n" + branch + "OK\n" + output, "A")
        self.reject(entry + branch + both + "\n" + output + output[4:], "A")
        self.reject(entry + branch + missing + "\n" + output, "A")
        self.reject(entry + branch + both + "\n" + output + "    I GUESS NOT\n" + output, "A")
        self.reject(entry + branch + both + " && A\n" + output, "A")

    def test_loss_and_recheck(self):
        prefix = entry + branch + both + "\n"
        reset = "        WHAT IF THIS IS A DREAM B == 7\n            A = NO CHANCE\n"
        for source, loss in [
            (prefix + reset + output, "A"),
            (prefix + "        REPEAT\n    " + output, "REPEAT"),
        ]:
            related, = self.reject(source, "A")
            self.assertEqual(source[related["start"]:related["end"]], loss)
            self.assertEqual(related["line"], 6 if loss == "A" else 5)
        self.execute(prefix + reset + "        A = 2\n    " + branch + both + "\n    " + output, "14\n")

    def test_errors(self):
        prefix = entry + '    STAY HERE PATH, ERR = ioRel("a", "a")\n'
        self.reject(prefix + branch + both + " && ERR == NO CHANCE\n" + output, "ERR", "E020")
        for condition in ["ERR == NO CHANCE && " + both, both + " && ERR == NO CHANCE"]:
            related = self.reject(prefix + branch + condition + "\n        TALK TO THE HAND PATH\n", "PATH")
            self.assertEqual([prefix[r["start"]:r["end"]] for r in related], ["ERR", 'ioRel("a", "a")'])
        self.reject(prefix + branch + both + ' && PATH == "."\n' + output, "PATH")
        self.execute("""LEARN IT WELL PRODUCT(A: int?, B: int?) (int, IoError?)
    STAY HERE PATH, ERR = ioRel("a", "a")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 0, ERR
    WHAT IF THIS IS A DREAM A == NO CHANCE || B == NO CHANCE || PATH != "."
        TAKE IT BACK 0, NO CHANCE
    TAKE IT BACK A * B, NO CHANCE

IT'S SHOWTIME
    STAY HERE N, ERR = PRODUCT(6, 7)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N
""", "42\n")

    def test_diagnostics(self):
        for suffix, code, token in [("bad", "E004", "bad"), ("", "E004", ""), ("4", "E010", "4")]:
            self.reject(entry + branch + both + " && " + suffix + "\n" + output, token, code)
        self.reject("""DO IT LEARN IT WELL MARK(N: int) bool
    TALK TO THE HAND N
    TAKE IT BACK AFFIRMATIVE

LEARN IT WELL TEST(A: int?, B: int?) bool
    TAKE IT BACK A != NO CHANCE && B != NO CHANCE && MARK(A * B)

IT'S SHOWTIME
    TALK TO THE HAND TEST(6, 7)
""", "MARK(", "E018")

    def test_growth(self):
        names = [f"N_{i}" for i in range(257)]
        source = "IT'S SHOWTIME\n" + "".join(f"    STAY HERE {n}: int? = 1\n" for n in names)
        guards = " && ".join(f"{n} != NO CHANCE" for n in names)
        self.execute(source + branch + guards + "\n        TALK TO THE HAND N_0 + N_256\n", "2\n")


if __name__ == "__main__":
    unittest.main()
