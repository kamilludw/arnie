"""Check the three link configurations produced by make."""
import subprocess
import unittest


class ComponentIdentity(unittest.TestCase):
    def test_components(self):
        for binary, expected in (
            ("build/bootstrap", b"driver=c scanner=c checker=c emitter=c\n"),
            ("build/mixed", b"driver=arnie scanner=arnie checker=c emitter=c\n"),
            ("build/arnie", b"driver=arnie scanner=arnie checker=arnie emitter=arnie\n"),
        ):
            with self.subTest(binary=binary):
                result = subprocess.run([binary, "--build-info"], capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected, b""))

    def test_output_failure(self):
        for binary in ("build/bootstrap", "build/mixed", "build/arnie"):
            with self.subTest(binary=binary), open(__file__, "rb") as readonly:
                result = subprocess.run([binary, "--build-info"], stdout=readonly)
                self.assertEqual(result.returncode, 2)
