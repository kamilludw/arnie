"""Serial translation profiling and publication of formatted diagnostics."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class Translation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'café "sample".arn'
        self.src.write_bytes(b"IT'S SHOWTIME\r\n    TALK TO THE HAND 42\r\n")

    def invoke(self, action, *args, binary="arnie", status=0):
        result = subprocess.run(["build/" + binary, action, self.src, *args],
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, status, result.stderr[:150])
        if status:
            self.assertFalse(result.stdout)
            self.assertTrue(result.stderr)
        return result.stdout, result.stderr

    def measured(self, mode, *files):
        out, err = self.invoke(mode, "--profile")
        self.assertEqual((out, b""), self.invoke(mode))
        self.assertTrue(out)
        info = json.loads(err)
        self.assertEqual(info['files'], len(files) + 1)
        self.assertEqual(info['source_bytes'], sum(f.stat().st_size for f in (self.src, *files)))
        self.assertEqual(list(info['phases']), ['collect', 'bodies'])
        for phase in info['phases'].values():
            self.assertGreater(phase['allocations'], 0)
            self.assertGreater(phase['requested_bytes'], phase['allocations'])
            self.assertGreater(phase['elapsed_ns'], 0)
            self.assertGreater(phase['peak_rss_bytes'], 0)
        return info['phases']

    def test_real_requests(self):
        first = self.measured("emit-c")
        second = self.measured("emit-c")
        self.src.write_text("IT'S SHOWTIME\n" + "    TALK TO THE HAND 42\n"*250)
        large = self.measured("emit-c")
        for phase in first:
            for field in ('allocations', 'requested_bytes'):
                self.assertEqual(first[phase][field], second[phase][field])
                self.assertGreater(large[phase][field], first[phase][field])

    def test_imports(self):
        lib = self.root / "lib"
        lib.mkdir()
        dep = lib / "value.arn"
        dep.write_text("## Answer.\nTURN IT ON LEARN IT WELL value() int\n    TAKE IT BACK 42\n")
        self.src.write_text("I HAVE DETAILED FILES lib\nIT'S SHOWTIME\n    TALK TO THE HAND lib.value()\n")
        self.measured("emit-c", dep)

    def test_private(self):
        self.src.write_text("IT'S SHOWTIME\n    TALK TO THE HAND driverMark(1)\n")
        self.measured("driver-c")
        self.assertEqual(self.invoke("emit-c", "--profile", status=1), self.invoke("emit-c", status=1))

    def test_rejections(self):
        for action in ["emit-c", "driver-c"]:
            for body in ["missing", "1 + NEGATIVE", "1 +"]:
                self.src.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + body + "\n")
                self.assertEqual(self.invoke(action, "--profile", status=1), self.invoke(action, status=1))
        for action, flags in [("emit-c", ["--jobs", "1"]), ("emit-c", ["--profile"]),
                              ("check", []), ("driver-c", ["--stats"]), ("build", [])]:
            self.invoke(action, *flags, "--profile", status=2)

    def test_formatted_locations(self):
        for expr in ["missing", '"oops', "1 +", "1 + NEGATIVE"]:
            with self.subTest(expr=expr):
                original = ("IT'S SHOWTIME\r\n  TALK TO THE HAND " + expr + "\r\n").encode()
                self.src.write_bytes(original)
                for flags in [(), ("--stdout",), ("--check",)]:
                    expected = self.invoke("fmt", *flags, status=1, binary="bootstrap")
                    self.assertEqual(self.invoke("fmt", *flags, status=1), expected)
                    self.assertEqual(self.src.read_bytes(), original)
