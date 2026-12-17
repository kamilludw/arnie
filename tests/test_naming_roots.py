"""Both compiler roots can be previewed without enabling the target grammar."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class NamingRoots(unittest.TestCase):
    def preview(self, source, *flags):
        cmd = ["python3", "-B", "tools/naming.py", "preview", source, *flags]
        p = subprocess.run(cmd, capture_output=True, timeout=120)
        self.assertEqual(p.returncode, 0, (p.stderr, p.stdout[:300]))
        report = json.loads(p.stdout)
        self.assertFalse(report["issues"])
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in report["files"].items():
                path = Path(tmp, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
            second = json.loads(subprocess.check_output([*cmd, "--against", tmp], timeout=120))
            self.assertEqual((second["issues"], second["files"], second["moves"]), ([], {}, []))
        return report["files"]

    def test_explicit_compiler_plans(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path("src").rglob("*.arn")}
        before = snapshot()
        raw = subprocess.run(["python3", "-B", "tools/naming.py", "preview", "src/scanner.arn"],
                             capture_output=True, timeout=120)
        self.assertEqual(raw.returncode, 1)
        self.assertFalse(json.loads(raw.stdout)["files"])
        files = self.preview("src/scanner.arn", "--choices", "tools/scanner-names.json")
        self.assertEqual(set(files), {"scanner.arn"} | {"SYNTAX/" + p.name for p in Path("src/syntax").glob("*.arn")})
        ir = files["SYNTAX/ir.arn"]
        self.assertIn('IS_LOOP = K == "REPEAT"', ir)
        self.assertIn("WHAT IF THIS IS A DREAM IS_LOOP &&", ir)
        self.assertIn("REPEAT I, CURRENT_TOKEN in U.TOKENS", files["SYNTAX/resolver.arn"])
        self.assertIn("CURRENT_TOKEN.TAG", files["SYNTAX/resolver.arn"])
        self.assertIn("SYNTAX.TOKEN(", files["scanner.arn"])
        driver = self.preview("src/driver.arn", "--driver")["driver.arn"]
        pattern = r"\bdriver[A-Z]\w*\("
        self.assertEqual(re.findall(pattern, driver), re.findall(pattern, Path("src/driver.arn").read_text()))
        self.assertEqual(snapshot(), before)
