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

    def test_stable_projections(self):
        source = """WHAT'S IN THIS Info
    words: [string]

LEARN IT WELL size(info: Info) int
    TAKE IT BACK string.length(info.words[0])

IT'S SHOWTIME
    STAY HERE info = Info(words = [string.concat("a", "b")])
"""
        read = "    TALK TO THE HAND size(info)\n"
        once = self.execute(source + read, b"2\n")
        many = self.execute(source + read * 12, b"2\n" * 12)
        self.assertEqual(many, once)

    def test_temporary_and_replaced_owners(self):
        self.execute("""WHAT'S IN THIS Info
    word: string

LEARN IT WELL wrap(text: string) Info
    TAKE IT BACK Info(word = text)

LEARN IT WELL last(words: [Info]) string
    TAKE IT BACK words[list.length(words) - 1].word

IT'S SHOWTIME
    LIQUID METAL info = wrap(string.concat("o", "k"))
    info = wrap(info.word)
    TALK TO THE HAND info.word
    TALK TO THE HAND wrap(string.concat("a", "b")).word
    TALK TO THE HAND [wrap(string.concat("c", "d"))][0].word
    TALK TO THE HAND last([wrap(string.concat("e", "f"))])
""", b"ok\nab\ncd\nef\n")

    def test_aliased_collections(self):
        self.execute("""WHAT'S IN THIS Shelf
    names: [string]
    prices: {string: string}

IT'S SHOWTIME
    LIQUID METAL shelf = Shelf(names = [string.concat("a", "b")], prices = {"ab": "old"})
    STAY HERE copy = shelf
    shelf = Shelf(names = list.append(shelf.names, shelf.names[0]), prices = map.put(shelf.prices, shelf.names[0], string.concat("n", "ew")))
    TALK TO THE HAND list.length(copy.names)
    TALK TO THE HAND shelf.names[1]
    STAY HERE original = copy.prices["ab"]
    WHAT IF THIS IS A DREAM original != NO CHANCE
        TALK TO THE HAND original
    STAY HERE current = shelf.prices["ab"]
    WHAT IF THIS IS A DREAM current != NO CHANCE
        TALK TO THE HAND current
""", b"1\nab\nold\nnew\n")

    def test_result_owner_dropped_before_first_binding(self):
        self.execute("""LEARN IT WELL pair() (string, string)
    TAKE IT BACK string.concat("a", "b"), string.concat("c", "d")

IT'S SHOWTIME
    STAY HERE first, second = pair()
    TALK TO THE HAND first
    TALK TO THE HAND second
""", b"ab\ncd\n")
