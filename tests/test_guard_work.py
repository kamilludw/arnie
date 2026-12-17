"""Checked-result dependencies under mutation and at scope boundaries."""
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

DEFS = """WHAT THE HELL ARE YOU Trouble
    Empty

LEARN IT WELL fetch(n: int) (int, int, Trouble?)
    TAKE IT BACK n, n, NO CHANCE

"""
MAIN = "IT'S SHOWTIME\n"
BIND = "    LIQUID METAL a, b, err = fetch(7)\n"
OK = "    WHAT IF THIS IS A DREAM err == NO CHANCE\n"


def workload(n, guarded):
    start = DEFS + MAIN + BIND if guarded else MAIN
    end = OK + "        TALK TO THE HAND total + a + b\n" if guarded else "    TALK TO THE HAND total\n"
    return (start + "    LIQUID METAL total = 0\n"
            + "".join(f"    STAY HERE value{i} = {i}\n" for i in range(n))
            + "".join(f"    total += value{i}\n" for i in range(n)) + end)


class GuardWork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.src = Path(tmp.name, "main.arn")
        cls.probe = Path(tmp.name, "checker")
        subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "seed/scanner.c",
                        "-o", cls.probe], check=True)

    def allocations(self, n, guarded):
        self.src.write_text(workload(n, guarded))
        p = subprocess.run([self.probe, "check-arnie", ".", self.src], check=True,
                           capture_output=True, text=True)
        stats = re.search(r"ARC allocations=(\d+) live=0 live_bytes=0 ", p.stderr)
        self.assertIsNotNone(stats, p.stderr)
        return int(stats[1])

    def test_assignment_scaling(self):
        for guarded in (False, True):
            with self.subTest(guarded=guarded):
                small, large = (self.allocations(n, guarded) for n in (200, 400))
                self.assertLess(large, 3 * small)

    def check(self, body, error=None):
        source = DEFS + MAIN + body
        self.src.write_text(source)
        p = subprocess.run(["build/arnie", "check", self.src, "--json"], capture_output=True)
        self.assertEqual(p.returncode, int(error is not None), p.stderr)
        if error:
            d = json.loads(p.stderr)
            self.assertEqual(d["code"], error)
            return source, d

    def test_guard_loss(self):
        for action in ("        err = NO CHANCE\n",
                       "        WHAT IF THIS IS A DREAM AFFIRMATIVE\n            err = NO CHANCE\n",
                       "        REPEAT\n            ABORT MISSION\n"):
            for name in ("a", "b"):
                with self.subTest(action=action, name=name):
                    source, d = self.check(BIND + OK + action + "    " + OK
                                           + f"            TALK TO THE HAND {name}\n", "E010")
                    self.assertEqual((d["start"], d["end"]), (len(source)-2, len(source)-1))
                    self.assertEqual([source[s["start"]:s["end"]] for s in d["related"]],
                                     ["err", "fetch(7)"])

    def test_other_results_and_sibling_scope(self):
        inner = ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n"
                 "        STAY HERE _, y2, inner = fetch(9)\n"
                 "        WHAT IF THIS IS A DREAM inner == NO CHANCE\n"
                 "            TALK TO THE HAND y2\n")
        self.check(BIND + "    LIQUID METAL _, y, other = fetch(8)\n" + OK +
                   "        TALK TO THE HAND a + b\n"
                   "        err = NO CHANCE\n"
                   "    WHAT IF THIS IS A DREAM other == NO CHANCE\n"
                   "        TALK TO THE HAND y\n" + inner * 2)

    def test_pending_error_and_optional_loss(self):
        self.check(BIND + "    err = NO CHANCE\n", "E020")
        self.check("    LIQUID METAL n: int? = 1\n"
                   "    WHAT IF THIS IS A DREAM n != NO CHANCE\n"
                   "        n = NO CHANCE\n"
                   "        TALK TO THE HAND n\n", "E010")
