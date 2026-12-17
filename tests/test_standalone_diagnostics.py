"""Project declaration errors must precede resolution of executable bodies."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class Standalone(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "declarations.arn"

    def diagnostic(self, data, point, code, message):
        self.src.write_bytes(data)
        line = 1 + data.count(b"\n", 0, point)
        col = point - data.rfind(b"\n", 0, point)
        report = dict(version=2, file=str(self.src), line=line, column=col, start=point, end=point,
                      code=code, message=message, related=[], expected=None, received=None, suggestion=None)
        for options in ([], ["--json"]):
            with self.subTest(options=options):
                result = subprocess.run(["build/arnie", "check", self.src, *options], capture_output=True)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                if options:
                    self.assertEqual(json.loads(result.stderr), report)
                else:
                    self.assertEqual(result.stderr, f"{self.src}:{line}:{col}: {code}: {message}\n".encode())

    def test_missing_entry_at_last_physical_line(self):
        fn = b"LEARN IT WELL copy(n: int) int\r\n    TAKE IT BACK missing"
        for data in (b"", b"# only\n", fn, fn + b"\r\n", fn + b"\r\n\r\n", fn + b"\r\n# end\r\n"):
            with self.subTest(data=data):
                point = data.removesuffix(b"\n").rfind(b"\n") + 1
                self.diagnostic(data, point, "E003", "expected IT'S SHOWTIME")

    def test_signature_before_invalid_body(self):
        prefix = "LEARN IT WELL first() string\r\n    TAKE IT BACK missing()\r\n\r\n# café\r\n"
        for decl in ("WHAT'S IN THIS Box\r\n    item: Absent",
                     "LEARN IT WELL use(n: [Absent]) int\r\n    TAKE IT BACK 0",
                     "LEARN IT WELL pair() (Absent, int)\r\n    TAKE IT BACK 1, 2"):
            with self.subTest(decl=decl):
                data = (prefix + decl + "\r\n").encode()
                self.diagnostic(data, data.index(b"Absent") + len(b"Absent"), "E017", "unknown record type")

    def test_forward_type_in_exported_library(self):
        self.src.write_text("## Copy a value.\nTURN IT ON LEARN IT WELL copy(x: Box) Box\n"
                            "    TAKE IT BACK x\n\nWHAT'S IN THIS Box\n    value: int\n")
        subprocess.run(["build/arnie", "check", self.src], check=True)
