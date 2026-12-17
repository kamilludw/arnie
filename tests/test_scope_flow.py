"""Sibling body checks should not scan unchanged scalar facts at each join."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class FlowCost(unittest.TestCase):
    def test_plain_joins(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "branch.arn")
            exe = Path(tmp, "probe")
            harness = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static size_t calls, bytes;
static int bodies;
static void count(const char *name, size_t n) {
    if (name && !strcmp(name,"syntax.projectBodies")) bodies = 1;
    if (bodies && !name) { ++calls; bytes += n; }
}
int main(int argc, char **argv) {
    checker_observe = count;
    int result = checker(argc,argv);
    printf("%zu %zu\n",calls,bytes);
    return result || !calls;
}
'''
            subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", exe],
                           input=harness.encode(), check=True)
            samples = []
            for n in (128, 256):
                src.write_text("IT'S SHOWTIME\n" +
                               ''.join(f"    STAY HERE v{i} = {i}\n" for i in range(n)) +
                               ''.join("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                                       f"        STAY HERE _ = v{i}\n" for i in range(n)))
                data = subprocess.check_output([exe, "check-arnie", ".", src], timeout=20)
                samples.append(tuple(map(int, data.split())))
            for before, after in zip(*samples):
                with self.subTest(before=before, after=after):
                    self.assertLess(after, 2.7 * before)

    def test_child_obligation(self):
        # The parent has no optional value. The child's checked error must
        # still be examined before the child environment is discarded.
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "error.arn")
            src.write_text("""WHAT THE HELL ARE YOU Problem
    Missing

LEARN IT WELL fetch(n: int) (int, Problem?)
    TAKE IT BACK n, NO CHANCE

IT'S SHOWTIME
    STAY HERE x = 1
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE _, issue = fetch(x)
        STAY HERE _ = issue
""")
            p = subprocess.run(["build/arnie", "check", src], capture_output=True)
            self.assertEqual(p.returncode, 1)
            self.assertIn(b"E020", p.stderr)
