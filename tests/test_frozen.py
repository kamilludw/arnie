"""The standalone runner must detect missing and malformed JSON."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Frozen(unittest.TestCase):
    def test_check_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            double = Path(tmp) / "double"
            double.write_text("""#!/bin/sh
case "$1:$2" in
    check:max.arn) exit 0 ;;
    check:scope.arn) echo malformed >&2; exit 1 ;;
esac
exec "$REAL" "$@"
""")
            double.chmod(0o700)
            proc = subprocess.run([sys.executable, "src/frozen.py", double], capture_output=True,
                                  env=dict(os.environ, REAL=str(Path("build/arnie").absolute())))
            self.assertEqual(proc.returncode, 1, proc)
            self.assertEqual(proc.stderr, b"")
            self.assertEqual(json.loads(proc.stdout)["divergences"], [
                {"case": "scope", "phase": "check", "differences": {
                    "diagnostic": [["E007", 35, 36], None], "stderr": ["", "malformed\n"]}},
                {"case": "max", "phase": "check", "differences": {
                    "stdout": ['{"version":2,"errors":[]}\n', ""]}},
            ])

    def test_round_trip(self):
        source = Path("examples/distribution/frozen.arn")
        for compiler in ("build/arnie", "build/bootstrap"):
            formatted = subprocess.check_output([compiler, "fmt", source, "--stdout"])
            self.assertEqual(formatted, source.read_bytes())
            self.assertEqual(subprocess.check_output([compiler, "run", source]),
                             Path("tests/output/frozen.txt").read_bytes())
