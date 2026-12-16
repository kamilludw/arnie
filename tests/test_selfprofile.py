import unittest
from tools.selfprofile import validate


class Profile(unittest.TestCase):
    def test_reject_mismatches(self):
        for result in [(0, b"", b""), (1, b"", b"E010"), (1, b"C", b"E007")]:
            with self.assertRaises(ValueError):
                validate(result, (1, b"", b"E007"))
        with self.assertRaises(ValueError):
            validate((0, b"changed", b""), (0, b"C", b""))
