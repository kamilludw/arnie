"""Count copies in the actual self-hosted checker, independent of wall time."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.bench import names


class BindingCost(unittest.TestCase):
    def test_binding_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = subprocess.check_output(["build/arnie", "emit-c", "src/scanner.arn"], text=True)
            # Add observation only to a disposable translation of the scanner.
            for statement, extra in (
                ("static List list_copy(", "static size_t slices, deletes, put_copies;\nstatic List list_copy("),
                ("if (!capacity) return (List){0};", "slices += hi-lo; if (!capacity) return (List){0};"),
                ("size_t count = (size_t)m.length - (skip != 0);",
                 "size_t count = (size_t)m.length - (skip != 0); if (skip) deletes += count; else put_copies += count;"),
            ):
                self.assertEqual(source.count(statement), 1)
                source = source.replace(statement, extra)
            source += """
__attribute__((destructor)) static void totals(void) {
    fprintf(stderr, "%zu %zu %zu\\n", slices, deletes, put_copies);
}
"""
            (root / "scanner.c").write_text(source)
            subprocess.run(["cc", "-std=c17", "scanner.c", "-o", "scanner"], cwd=root, check=True)
            for n in (500, 1000, 2000, 4000):
                with self.subTest(n=n):
                    (root / "main.arn").write_text(names(n))
                    result = subprocess.run(["./scanner", "check-arnie", ".", "main.arn"],
                                            cwd=root, capture_output=True, check=True, timeout=30)
                    self.assertEqual(result.stdout, b"")
                    copies = tuple(map(int, result.stderr.split()))
                    self.assertEqual(len(copies), 3)
                    print(n, "bindings, copied list/delete/put", copies, flush=True)
                    self.assertLess(sum(copies), 10*n, copies)
