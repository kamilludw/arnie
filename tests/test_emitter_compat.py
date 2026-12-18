"""Public C must preserve interface behavior and runtime faults across emitters."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class NativeCompatibility(unittest.TestCase):
    def compare(self, source, expected):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "main.arn")
            src.write_bytes(source)
            exe = src.with_suffix("")
            for compiler, peer in [("build/bootstrap", "build/mixed"),
                                   ("build/arnie", "build/independent")]:
                with self.subTest(compiler=compiler):
                    generated = []
                    for tool in (compiler, peer, compiler):
                        p = subprocess.run([tool, "emit-c", src], capture_output=True, timeout=20)
                        self.assertEqual((p.returncode, p.stderr), (0, b""))
                        self.assertTrue(p.stdout)
                        generated.append(p.stdout)
                    self.assertEqual(generated[0], generated[1])
                    self.assertEqual(generated[0], generated[2])
                    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe],
                                   input=generated[0], check=True, timeout=30)
                    program = subprocess.run([exe], capture_output=True, timeout=10)
                    self.assertEqual((program.returncode, program.stdout, program.stderr), expected)

    def test_interfaces(self):
        self.compare(Path("examples/interfaces.arn").read_bytes(),
                     (0, Path("tests/output/interfaces.txt").read_bytes(), b""))

    def test_faults(self):
        for op, reason in [("+ 1", "integer overflow"), ("/ (n - n)", "division by zero")]:
            source = ("IT'S SHOWTIME\n    LIQUID METAL n = 9223372036854775807\n"
                      f"    TALK TO THE HAND n {op}\n")
            self.compare(source.encode(), (1, b"", f"line 3: {reason}\n".encode()))
