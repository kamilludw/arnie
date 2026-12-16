import unittest
from tools.selfcheck import compare


class FixedPoint(unittest.TestCase):
    def test_changed_output(self):
        original = {"scanner.c": b"int x;", "bad.json": b'{"line":2}'}
        compare(original, original.copy())
        for name in original:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                compare(original, {**original, name: original[name] + b" "})
            with self.subTest(missing=name), self.assertRaisesRegex(ValueError, name):
                compare(original, {k: v for k, v in original.items() if k != name})
