"""Require full discovery, process isolation and exact result accounting."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ParallelDiscovery(unittest.TestCase):
    def fixture(self, extra=""):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / "tests").mkdir()
        (root / "tools").mkdir()
        (root / "build").mkdir()
        (root / "build/arnie").write_text("original")
        (root / "build/stage").mkdir()
        for path in ("ir.inc", "version.inc", "stage/scanner.c", "stage/driver.c"):
            (root / "build" / path).write_text(path)
        for name in ("alpha", "beta"):
            (root / f"tests/test_{name}.py").write_text("""import os
from pathlib import Path
import unittest
class Case(unittest.TestCase):
    def test_isolation(self):
        self.assertEqual(os.environ['CFLAGS'], '-fsanitize=address,undefined')
        for artifact in ("ir.inc", "version.inc", "stage/scanner.c", "stage/driver.c"):
            self.assertEqual((Path("build") / artifact).read_text(), artifact)
        path = Path('build/arnie')
        self.assertEqual(path.read_text(), 'original')
        path.write_text('changed')
""" + extra)
        recipe = next(line for line in Path("Makefile").read_text().splitlines()
                      if "unittest discover" in line).split("&& ")[-1].strip()
        if Path("tools/parallel.py").is_file():
            shutil.copy("tools/parallel.py", root / "tools")
        result = subprocess.run(recipe, shell=True, cwd=root, timeout=30, capture_output=True,
                                env=dict(os.environ, CFLAGS="-fsanitize=address,undefined"))
        return result, root

    def test_isolated_discovery(self):
        result, root = self.fixture()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((root / "build/arnie").read_text(), "original")
        self.assertIn(b"2 unique tests", result.stderr)
        self.assertIn(b"Ran 2 tests", result.stderr)

    def test_unsuccessful(self):
        for body in ("self.fail('bad')", "self.skipTest('bad')", "raise RuntimeError('bad')",
                     "os._exit(37)", "os._exit(0)"):
            with self.subTest(body=body):
                result, _ = self.fixture("        " + body + "\n")
                self.assertNotEqual(result.returncode, 0)
        result, _ = self.fixture("    @unittest.expectedFailure\n    def test_expected(self): self.fail()\n")
        self.assertNotEqual(result.returncode, 0)

    def test_accounting(self):
        from tools.parallel import account, parse
        expected = ["test_a.T.test_one", "test_b.T.test_two"]
        account(expected, [expected[:1], expected[1:]])
        noisy = ("test_one (test_a.T) ... compiler diagnostics\nwarning (unused) in module\nok\n"
                 "test_two (test_b.T.test_two) ... ok\nRan 2 tests in 0.12s\n\nOK\n")
        self.assertEqual(parse(noisy, expected), expected)
        for bad in (noisy.replace("test_a.T", "unknown.T"), noisy.replace("test_one", "test_two"),
                    noisy.replace("Ran 2", "Ran 1"), noisy.replace("OK", "OK (skipped=1)")):
            with self.assertRaises(ValueError):
                parse(bad, expected)
        for batches in ([expected, expected[:1]], [expected[:1]], [expected, ["unknown"]],
                        [expected[:1], expected[:1]], [[], []]):
            with self.assertRaises(ValueError):
                account(expected, batches)
        with self.assertRaises(ValueError):
            account(expected + expected, [expected, expected])
