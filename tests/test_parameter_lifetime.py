"""Measure real ownership operations in the emitted program."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class ParameterLifetime(unittest.TestCase):
    def execute(self, source, expected):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "borrow.arn"
            exe = Path(directory) / "program"
            path.write_text(source)
            generated = subprocess.check_output(["build/arnie", "emit-c", path])
            subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                            "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                           input=generated, check=True)
            result = subprocess.run([exe], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected)
            stats = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n",
                                 result.stderr)
            self.assertIsNotNone(stats, result.stderr)
            return tuple(map(int, stats.groups()))

    def test_scalar_result_from_temporary(self):
        stats = self.execute("""LEARN IT WELL count(text: string) int
    WHAT IF THIS IS A DREAM text == ""
        TAKE IT BACK 0
    TAKE IT BACK string.length(text)

LEARN IT WELL twice(text: string) int
    TAKE IT BACK count(text) + count(text)

IT'S SHOWTIME
    TALK TO THE HAND twice(string.concat("a", "b"))
""", b"4\n")
        self.assertEqual(stats, (1, 0, 1))

    def test_result_outlives_caller_temporary(self):
        stats = self.execute("""LEARN IT WELL identity(text: string) string
    TAKE IT BACK text

IT'S SHOWTIME
    TALK TO THE HAND identity(string.concat("a", "b"))
""", b"ab\n")
        self.assertEqual(stats, (1, 1, 2))

    def test_tail_and_collection_alias(self):
        self.execute("""LEARN IT WELL grow(data: [string]) [string]
    TAKE IT BACK list.append(data, string.concat("x", "y"))

LEARN IT WELL swap(n: int, a: string, b: string) string
    WHAT IF THIS IS A DREAM n == 0
        TAKE IT BACK a
    TAKE IT BACK swap(n - 1, b, a)

IT'S SHOWTIME
    STAY HERE names = [string.concat("a", "b")]
    STAY HERE extended = grow(names)
    STAY HERE other = grow(names)
    TALK TO THE HAND list.length(names)
    TALK TO THE HAND other[0]
    TALK TO THE HAND swap(10001, names[0], extended[1])
""", b"1\nab\nxy\n")
