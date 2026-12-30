"""Native checked failures must refer to the file containing the expression."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

compiler = Path(sys.argv.pop(1)).resolve()
cases = [
    ("10 / N", 0, "division by zero"),
    ("10 % N", 0, "division by zero"),
    ("9223372036854775807 + N", 1, "integer overflow"),
    ('bytes.at(bytes.encode("x"), N)', 1, "byte range out of bounds"),
    ('bytes.length(bytes.slice(bytes.encode("x"), N, 1))', -1, "byte range out of bounds"),
    ("bytes.length(bytes.fromInt(N))", 256, "byte range out of bounds"),
    ("bytes.length(bytes.fromInts([0, N]))", 256, "byte range out of bounds"),
    ("[7][N]", -1, "list range out of bounds"),
    ("list.length([7][0..N])", 2, "list range out of bounds"),
    ("list.length(list.put([7], N, 9))", 1, "list range out of bounds"),
]


class Locations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.arn"
        (self.root / "LIB").mkdir()
        self.source = self.root / "LIB" / "value.arn"

    def command(self, *args, status=0):
        p = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, status, p)
        return p.stdout, p.stderr

    def fixture(self, expr, n):
        body = f"""## Read an integer.
TURN IT ON LEARN IT WELL VALUE(N: int) int
    TAKE IT BACK {expr}
"""
        self.source.write_bytes(body.replace("\n", "\r\n").encode())
        self.main.write_text(f"""I HAVE DETAILED FILES LIB

COME OVER AND FIND OUT "bad"
    NO FEAR LIB.VALUE({n}) == 1

COME OVER AND FIND OUT "next"
    NO FEAR AFFIRMATIVE

IT'S SHOWTIME
    TALK TO THE HAND LIB.VALUE({n})
""")
        self.command(compiler, "check", self.main)

    def test_modes(self):
        for expr, n, message in cases:
            self.fixture(expr, n)
            token = expr[expr.index("(")+1:-1] if ".length(" in expr else expr
            data = self.source.read_bytes()
            start = data.index(token.encode())
            column = start - data.rindex(b"\n", 0, start)
            diagnostic = f"./LIB/value.arn:3:{column}: {message}\n"
            with self.subTest(expr=expr, mode="run"):
                self.assertEqual(self.command(compiler, "run", self.main, status=1), ("", diagnostic))
            with self.subTest(expr=expr, mode="debug"):
                self.command(compiler, "build", self.main, "-o", "app", "--debug")
                self.assertEqual(self.command("./app", status=1), ("", diagnostic))
            with self.subTest(expr=expr, mode="test"):
                self.assertEqual(self.command(compiler, "test", self.main, status=1),
                                 ("FAIL bad\n" + diagnostic + "PASS next\n1 passed, 1 failed\n", ""))
            with self.subTest(expr=expr, mode="json"):
                out, err = self.command(compiler, "test", self.main, "--json", status=1)
                self.assertEqual(err, "")
                self.assertEqual(json.loads(out)["tests"][0], dict(
                    name="bad", passed=False, message=message, output="", line=3,
                    column=column, start=start, end=start+len(token)))

    def test_nested_cache(self):
        self.fixture("10 / N", 0)
        (self.root / "OUTER").mkdir()
        (self.root / "OUTER" / "call.arn").write_text("""I HAVE DETAILED FILES LIB

## Forward the input.
TURN IT ON LEARN IT WELL VALUE(N: int) int
    TAKE IT BACK LIB.VALUE(N)
""")
        self.main.write_text(self.main.read_text().replace("LIB", "OUTER"))
        self.command(compiler, "fmt", "main.arn", "--check")
        cache = ("--cache", "objects")
        for name in ("value.arn", "value.arn", 'new"%s.arn'):
            if name != self.source.name:
                self.source = self.source.rename(self.source.with_name(name))
            self.command(compiler, "build", self.main, "-o", "app", *cache, "--jobs", "2")
            self.assertEqual(self.command(compiler, "explain", self.main, *cache),
                             ("hit root\nhit OUTER\nhit LIB\n", ""))
            with self.subTest(name=name):
                self.assertEqual(self.command("./app", status=1),
                                 ("", f"./LIB/{name}:3:18: division by zero\n"))
        self.assertEqual(self.command(compiler, "emit-c", self.main),
                         self.command(compiler, "emit-c", "main.arn"))

    def test_root_directory(self):
        self.main.write_text("IT'S SHOWTIME\n    TALK TO THE HAND DIVIDE(0)\n")
        (self.root / "second.arn").write_text("""LEARN IT WELL DIVIDE(N: int) int
    TAKE IT BACK 10 / N
""")
        self.assertEqual(self.command(compiler, "run", self.root, status=1),
                         ("", "second.arn:2:18: division by zero\n"))

    def test_locked_dependency(self):
        self.source.parent.rmdir()
        self.command(compiler, "new", ".", "DEMO")
        with (self.root / "arnie.mod").open("a") as manifest:
            manifest.write("require LIB >=1.0.0 <2.0.0\n")
        package = self.root / "registry" / "LIB" / "1.0.0"
        package.mkdir(parents=True)
        (package / "arnie.mod").write_text("module LIB\n")
        self.source = package / "value.arn"
        self.fixture("10 / N", 0)
        self.command(compiler, "lock", ".")
        original = self.command(compiler, "emit-c", ".")
        self.command(compiler, "vendor", ".")
        self.assertEqual(original, self.command(compiler, "emit-c", "."))
        self.assertEqual(self.command(compiler, "run", self.main, status=1),
                         ("", "./LIB/value.arn:3:18: division by zero\n"))

    def test_single(self):
        self.main.write_text("""LEARN IT WELL VALUE(N: int) int
    TAKE IT BACK 10 / N

IT'S SHOWTIME
    TALK TO THE HAND VALUE(0)
""")
        self.assertEqual(self.command(compiler, "run", self.main, status=1),
                         ("", "line 2: division by zero\n"))


if __name__ == "__main__":
    unittest.main()
