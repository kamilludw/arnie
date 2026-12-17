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
