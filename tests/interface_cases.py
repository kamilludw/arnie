"""Current runners must use verified interface dispatch, including unused signatures."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


SOURCE = Path("examples/interfaces.arn").read_text()
COMMANDS = ("test", "test-ir", "bench", "bench-ir")


class InterfaceCases(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name, "cases.arn")

    def invoke(self, command, status=0, compiler="arnie"):
        args = [Path("build", compiler).resolve(), command, self.path]
        if command in COMMANDS:
            args.append("--json")
        result = subprocess.run(args, cwd=self.path.parent, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertFalse(result.stdout if status else result.stderr)
        return json.loads(result.stderr if status else result.stdout)

    def check_cases(self, source, checksum):
        self.path.write_text(source)
        for compiler in ("arnie", "independent"):
            for command in COMMANDS:
                with self.subTest(compiler=compiler, command=command):
                    report = self.invoke(command, compiler=compiler)
                    self.assertEqual((report["passed"], report["failed"]), (1, 0))
                    if command.startswith("test"):
                        self.assertEqual(report["tests"], [
                            {"name": "test", "passed": True, "output": ""}])
                    else:
                        bench, = report["benchmarks"]
                        self.assertEqual((bench["name"], bench["checksum"]), ("bench", checksum))

    def test_unused_signature(self):
        self.assertEqual(SOURCE.index("YOU ARE JOHN CONNOR"), 94)
        self.check_cases(SOURCE + '''
COME OVER AND FIND OUT "test"
    NO FEAR AFFIRMATIVE

LET'S KICK SOME ICE "bench"
    TAKE IT BACK 1
''', 1)

    def test_dispatch_and_interface_result(self):
        self.check_cases(SOURCE + '''
WHAT'S IN THIS SCALE
    FACTOR: int

YOU ARE JOHN CONNOR READER for SCALE
    LEARN IT WELL READ(N: int) int
        TAKE IT BACK self.FACTOR * N

LEARN IT WELL SELECT_READER(ADD: bool) READER
    WHAT IF THIS IS A DREAM ADD
        TAKE IT BACK METER(VALUE = 40)
    TAKE IT BACK SCALE(FACTOR = 5)

COME OVER AND FIND OUT "test"
    NO FEAR MEASURE(SELECT_READER(AFFIRMATIVE)) == 42
    NO FEAR MEASURE(SELECT_READER(NEGATIVE)) == 10

LET'S KICK SOME ICE "bench"
    TAKE IT BACK MEASURE(SELECT_READER(AFFIRMATIVE)) + MEASURE(SELECT_READER(NEGATIVE))
''', 52)

    def test_invalid_receiver(self):
        source = SOURCE + '''
# café
COME OVER AND FIND OUT "bad"
    NO FEAR MEASURE(1) == 42

LET'S KICK SOME ICE "bench"
    TAKE IT BACK 1
'''
        data = source.replace("\n", "\r\n").encode()
        self.path.write_bytes(data)
        start = data.index(b"1)")
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(self.invoke(command, 1),
                                 {"code": "E010", "start": start, "end": start + 1})

    def test_restricted_scanner(self):
        self.path.write_text(SOURCE)
        error = self.invoke("scanner-ir", 1)
        self.assertEqual((error["code"], error["start"], error["end"], error["message"]),
                         ("E003", 94, 113, "unsupported IR declaration"))


if __name__ == "__main__":
    unittest.main()
