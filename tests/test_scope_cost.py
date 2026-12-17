"""Exercise the translated resolver with active parents and sibling scopes."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


def siblings(n):
    return ("IT'S SHOWTIME\n" +
            ''.join(f"    STAY HERE outer{i} = {i}\n" for i in range(n)) +
            ''.join("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                    f"        STAY HERE inner = outer{i}\n"
                    "        STAY HERE _ = inner\n" for i in range(n)))


class Scopes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "scopes.arn"

    def check(self, source, status=0):
        self.path.write_text(source)
        mode = "--json" if status else "--stats"
        result = subprocess.run(["build/arnie", "check", self.path, mode], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, status, result.stderr[:250])
        self.assertFalse(result.stdout if status else result.stderr)
        return json.loads(result.stderr if status else result.stdout)

    def test_resolver_growth(self):
        # Count successful allocations only between project entry and body
        # checking. Parsing, flow analysis and output costs are separate.
        probe = r'''
#define main scanner
#include "seed/scanner.c"
#undef main
static size_t calls, total;
static int measuring;
static void count(const char *name, size_t bytes) {
    if (!name) {
        if (measuring) { ++calls; total += bytes; }
    } else if (!strcmp(name,"syntax.project")) measuring = 1;
    else if (!strcmp(name,"syntax.projectBodies")) measuring = 0;
}
int main(int argc, char **argv) {
    scanner_observe = count;
    int result = scanner(argc,argv);
    printf("%zu %zu\n",calls,total);
    return result || measuring || !total;
}
'''
        exe = self.root / "probe"
        subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", exe],
                       input=probe.encode(), check=True)
        sizes = []
        for n in (128, 256, 512):
            self.assertEqual(self.check(siblings(n))["name_probes"], 2*n)
            data = subprocess.check_output([exe, "check-arnie", ".", self.path], timeout=20)
            sizes.append(tuple(map(int, data.split())))
        for a, b in zip(sizes, sizes[1:]):
            with self.subTest(smaller=a, larger=b):
                self.assertLess(b[1], 2.7 * a[1])
                self.assertLess(b[0], 2.7 * a[0])

    def test_outer_collision_and_sibling_reuse(self):
        # xBA and xAb share a hash. Keep the older comparison first.
        prefix = "IT'S SHOWTIME\n    STAY HERE xBA = 1\n"
        branch = ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                  "        STAY HERE xAb = xBA\n"
                  "        WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                  "            STAY HERE copy = xAb\n"
                  "            TALK TO THE HAND copy\n"
                  "            TALK TO THE HAND xBA\n")
        src = prefix + branch * 2 + "    TALK TO THE HAND xBA\n"
        self.assertEqual(self.check(src)["name_probes"], 13)
        self.assertEqual(subprocess.check_output(["build/arnie", "run", self.path]), b"1\n" * 5)
        bad = self.check(src + "    TALK TO THE HAND xAb\n", 1)
        self.assertEqual((bad["code"], bad["start"]), ("E007", len(src) + 21))
        duplicate = self.check(src.replace("copy =", "xBA =", 1), 1)
        self.assertEqual(duplicate["code"], "E009")
        self.assertEqual(duplicate["related"][0]["start"], src.index("xBA"))

    def test_unused_is_local_to_binding(self):
        src = siblings(3).replace("STAY HERE _ = inner", "STAY HERE _ = 0", 1)
        bad = self.check(src, 1)
        self.assertEqual((bad["code"], bad["start"]), ("E014", src.index("inner")))
