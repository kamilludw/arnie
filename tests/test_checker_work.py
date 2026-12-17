"""Executable entry checks and storage used by the translated checker."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class Entry(unittest.TestCase):
    def test_exported_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "helper.arn")
            out = Path(tmp, "out")
            for body in ("missing(n)", "n"):
                path.write_bytes(("## Read a value.\r\nTURN IT ON LEARN IT WELL read(n: int) int\r\n"
                                  "    TAKE IT BACK " + body + "\r\n").encode())
                check = subprocess.run(["build/arnie", "check", path], capture_output=True)
                self.assertEqual(check.returncode, int(body != "n"))
                if body != "n":
                    self.assertIn(b"E019: unknown function", check.stderr)
                for args in (["emit-c", path], ["build", path, "-o", out, "--cache", Path(tmp, "cache")]):
                    with self.subTest(args=args, body=body):
                        result = subprocess.run(["build/arnie", *args], capture_output=True)
                        self.assertEqual((result.returncode, result.stdout), (1, b""))
                        self.assertEqual(result.stderr, f"{path}:3:1: E003: expected IT'S SHOWTIME\n".encode())
                        self.assertFalse(out.exists())


class Storage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name)
        cls.exe = cls.root / "checker"
        # Count successful storage requests in the same generated scanner used
        # for bootstrapping. A clock threshold would depend on host load.
        harness = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static size_t requests, total;
static void count(const char *name, size_t bytes) {
    if (!name) { requests++; total += bytes; return; }
    printf("%s %zu %zu\n",name,requests,total);
    requests = total = 0;
}
int main(int argc, char **argv) {
    checker_observe = count;
    int result = checker(argc,argv);
    count("finish",0);
    return result;
}
'''
        subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", cls.exe],
                       input=harness.encode(), check=True)

    def measure(self, n, repeated=False):
        src = self.root / "work.arn"
        src.write_text("IT'S SHOWTIME\n" +
                       "".join(f"    STAY HERE item{i} = {i}\n" for i in range(n)) +
                       "".join(f"    STAY HERE _ = item{i}\n" for i in range(n)) +
                       "    STAY HERE _ = item0\n" * (n if repeated else 0))
        report = subprocess.check_output([self.exe, "check-arnie", ".", src], text=True)
        return {phase: (int(count), int(size)) for phase, count, size in
                (line.split() for line in report.splitlines())}

    def test_repeat_reads(self):
        small, large = (self.measure(n, True)["syntax.projectBodies"][1] for n in (250, 500))
        self.assertLess(large, 3 * small)

    def test_scalar_bindings(self):
        n = 500
        stages = self.measure(n)
        # No interpolation means the existing token array can be reused.
        with self.subTest(phase="expansion"):
            self.assertLess(stages["syntax.project"][1], n * 64)
        with self.subTest(phase="resolution"):
            self.assertLess(stages["syntax.projectBodies"][0], n * 14)
        with self.subTest(phase="checking"):
            self.assertLess(stages["finish"][0], n * 20)
