"""Malformed JSON must not be accepted or treated as a valid mismatch."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


COMPILERS = ("build/arnie", "build/bootstrap")
TOKENS = ("NaN", "Infinity", "-Infinity")


class Nonfinite(unittest.TestCase):
    def test_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "expected.json"
            for compiler in COMPILERS:
                for token in (*TOKENS, '"NaN"', "2"):
                    with self.subTest(compiler=compiler, token=token):
                        report.write_text('{"schema":' + token + '}')
                        proc = subprocess.run([compiler, "provenance", ".", "--verify", report],
                                              capture_output=True, timeout=30)
                        self.assertEqual(proc.stdout, b"")
                        if token in TOKENS:
                            self.assertEqual(proc.returncode, 2, proc)
                            self.assertTrue(proc.stderr.startswith(b"provenance:"), proc)
                        else:
                            self.assertEqual(proc.returncode, 1, proc)
                            self.assertEqual(proc.stderr, b"provenance mismatch: schema\n")

    def test_frozen_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            double = Path(tmp) / "double"
            commands = ["#!/bin/sh", 'case "$1:$2" in']
            expected = []
            cases = (("syntax", "E003", 36, 36), ("type", "E010", 37, 45), ("scope", "E007", 35, 36))
            for (name, code, start, end), token in zip(cases, TOKENS):
                raw = (f'{{"version":2,"code":"{code}","start":{start},"end":{end},'
                       f'"related":[{token}]}}')
                commands.append(f"check:{name}.arn) echo '{raw}' >&2; exit 1 ;;")
                expected.append({"case": name, "phase": "check", "differences": {
                    "diagnostic": [[code, start, end], None], "stderr": ["", raw + "\n"]}})
            commands.extend(["esac", 'exec "$REAL" "$@"'])
            double.write_text("\n".join(commands) + "\n")
            double.chmod(0o700)
            for compiler in COMPILERS:
                with self.subTest(compiler=compiler):
                    proc = subprocess.run([compiler, "conformance", "--frozen", double],
                                          env=dict(os.environ, REAL=str(Path(compiler).absolute())),
                                          capture_output=True, timeout=60)
                    self.assertEqual(proc.returncode, 1, proc)
                    self.assertEqual(proc.stderr, b"")
                    self.assertEqual(json.loads(proc.stdout)["divergences"], expected)
