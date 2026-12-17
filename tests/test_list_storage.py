"""Observe generated list storage with and without aliases and instrumentation."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


GROW = """IT'S SHOWTIME
    LIQUID METAL xs: [int] = []
    REPEAT list.length(xs) < {size}
        xs = list.append(xs, list.length(xs))
{extra}    TALK TO THE HAND list.length(xs)
"""


class ListStorage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "main.arn"

    def execute(self, binary, action, *flags):
        program = self.root / "out.c"
        program.write_bytes(subprocess.check_output(["build/" + binary, action, self.path]))
        exe = self.root / "out"
        subprocess.run(["cc", "-std=c17", *flags, program, "-o", exe], check=True)
        result = subprocess.run([exe], capture_output=True, timeout=10, check=True)
        return result.stdout, result.stderr

    def test_growth(self):
        extra = """    STAY HERE snapshot = xs
    xs = list.append(xs, xs[2])
    TALK TO THE HAND snapshot[2]
    TALK TO THE HAND list.length(snapshot)
    TALK TO THE HAND xs[4]
"""
        for n, branch, output, copied, changes in [
            (0, "", b"0\n", 0, 0), (7, "", b"7\n", 0, 3),
            (8, "", b"8\n", 0, 4), (4, extra, b"2\n4\n2\n5\n", 32, 4),
        ]:
            self.path.write_text(GROW.format(size=n, extra=branch))
            expected = output, f"LIST copied_bytes={copied} capacity_changes={changes}\n".encode()
            for binary, action in [("mixed", "emit-c"), ("arnie", "emit-c"), ("arnie", "emit-ir")]:
                with self.subTest(n=n, binary=binary, action=action):
                    self.assertEqual(self.execute(binary, action, "-DARNIE_LIST_STATS"), expected)

    def test_discarded_longer_prefix(self):
        self.path.write_text("""IT'S SHOWTIME
    LIQUID METAL xs = [string.concat("a", "b")]
    xs = list.append(xs, xs[0])
    STAY HERE _ = list.append(xs, "c")
    xs = list.append(xs, "d")
    REPEAT x in xs
        TALK TO THE HAND x
""")
        self.assertEqual(self.execute("arnie", "emit-c"), (b"ab\nab\nd\n", b""))
        out, stats = self.execute("arnie", "emit-c", "-fsanitize=address,undefined",
                                  "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS")
        self.assertEqual(out, b"ab\nab\nd\n")
        self.assertEqual(stats.splitlines()[0], b"LIST copied_bytes=16 capacity_changes=3")
        self.assertIn(b" live=0 live_bytes=0 ", stats)

    def test_embedded_counters(self):
        self.path.write_text(GROW.format(size=4, extra=""))
        c = self.root / "embed.c"
        exe = self.root / "embed"
        body = subprocess.check_output(["build/arnie", "emit-ir", self.path], text=True)
        c.write_text("#define main grow\n#define ARNIE_LIST_STATS\n" + body + """
#undef main
int main(void) {
    if (grow()) return 1;
    printf("%zu %zu\\n", list_copied_bytes, list_capacity_changes);
    return 0;
}
""")
        subprocess.run(["cc", "-std=c17", c, "-o", exe], check=True)
        result = subprocess.run([exe], capture_output=True, check=True)
        self.assertEqual((result.stdout, result.stderr), (b"4\n0 3\n", b""))

    def test_scalar_program(self):
        self.path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 2\n")
        self.assertEqual(self.execute("arnie", "emit-c", "-DARNIE_LIST_STATS"), (b"2\n", b""))

    def test_invalid_lists(self):
        for expr in ["[1][0..]", "[1][..1]", "[1][]", "[]", '[1, "x"]', "[1][NEGATIVE]",
                     "[1][0..NEGATIVE]", 'list.append([1], "x")', "1[0]", "[1] == [1]",
                     "list.length(1)", "list.append(1, 2)"]:
            with self.subTest(expr=expr):
                self.path.write_bytes(("IT'S SHOWTIME\r\n    STAY HERE _ = " + expr + "\r\n").encode())
                def diagnostic(binary):
                    r = subprocess.run(["build/" + binary, "check", self.path, "--json"],
                                       capture_output=True, timeout=10)
                    self.assertEqual((r.returncode, r.stdout), (1, b""))
                    return json.loads(r.stderr)
                self.assertEqual(diagnostic("arnie"), diagnostic("mixed"))
