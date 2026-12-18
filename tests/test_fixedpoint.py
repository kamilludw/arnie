import unittest
from tools.fixedpoint import verify_counts


class AllocationCheck(unittest.TestCase):
    def test_require_both_roots_and_no_leaks(self):
        row = b"ARC allocations=3 live=0 live_bytes=0 retains=2 releases=5\n"
        self.assertEqual(verify_counts(row * 2), [3, 3])
        for report in (row, row * 3, row + row.replace(b"live=0", b"live=1"),
                       row + row.replace(b"bytes=0", b"bytes=1"), b"warning\n" + row * 2):
            with self.assertRaises(ValueError):
                verify_counts(report)


class InterfaceArtifacts(unittest.TestCase):
    def test_public_translation_and_restricted_diagnostic(self):
        from tools.fixedpoint import artifacts, run
        source = "examples/interfaces.arn"
        compiler = "build/arnie"
        stage = artifacts(compiler)
        self.assertEqual(stage[source + ".c"], run(compiler, "emit-ir", source))
        self.assertEqual(stage[source + ".err"], run(compiler, "scanner-ir", source, status=1))
        self.assertIn(b"unsupported IR declaration", stage[source + ".err"])
