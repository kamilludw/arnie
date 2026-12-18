"""Check the copyable transition examples against the actual project grammars."""
import json
from pathlib import Path
import shlex
import subprocess
import unittest


class Commands(unittest.TestCase):
    def command(self, args, status):
        command = "python3 -B tools/naming.py " + args
        for filename in ("README.md", "docs/guide.md", "docs/spec.md"):
            self.assertIn(command, Path(filename).read_text().splitlines(), filename)
        result = subprocess.run(shlex.split(command), capture_output=True, timeout=30)
        self.assertEqual((result.returncode, result.stderr), (status, b""))
        return json.loads(result.stdout)

    def test_legacy(self):
        compiler = " --compiler build/compatibility/build/arnie"
        for name, target, sites in (("namechoices", "USER_ID", [(28, 34), (54, 60)]),
                                    ("interfaces", "METER", [(72, 77), (306, 311)])):
            source = Path(f"tools/fixtures/examples/{name}.arn")
            original = source.read_bytes()
            issue, = self.command(f"check {source}" + compiler, 1)["issues"]
            self.assertEqual((issue["code"], issue["target"]), ("collision", target))
            self.assertEqual([(s["start"], s["end"]) for s in issue["sites"]], sites)
            for site in issue["sites"]:
                self.assertEqual(original[site["start"]:site["end"]].decode(), site["name"])
            self.assertEqual(self.command(f"check examples/{name}.arn", 0), {"issues": []})
            self.assertEqual(source.read_bytes(), original)

    def test_review(self):
        source = Path("tools/fixtures/examples/namechoices.arn")
        before = source.read_bytes()
        choice = " --choices tools/example-names.json"
        data = self.command(f"preview {source} --compiler build/compatibility/build/arnie" + choice, 0)
        self.assertEqual(data, dict(files={source.name: Path("examples/namechoices.arn").read_text()},
                                    issues=[], moves=[]))
        self.assertEqual(before, source.read_bytes())
        bad = subprocess.run(["python3", "-B", "tools/naming.py", "preview", "examples/namechoices.arn",
                              *choice.split()], capture_output=True, timeout=30)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("stale file", json.loads(bad.stdout)["issues"][0]["message"])

    def test_root_recipe(self):
        # Suppress recursive recipes while inspecting the top-level test plan.
        plan = subprocess.check_output(["make", "-n", "MAKE=:", "test"], text=True, timeout=30)
        self.assertEqual(plan.splitlines().count("python3 -B tests/migration_commands.py"), 1)

    def test_showcase(self):
        script = Path("showcase/run.sh").read_text()
        for action in ("fmt", "check", "run", "build", "emit-c"):
            self.assertIn("../build/arnie " + action + " ", script)
        self.assertNotIn("dual.build(", script)
        self.assertIn("readFileSync('../build/arnie')", Path("showcase/benchmark.mjs").read_text())


if __name__ == "__main__":
    unittest.main()
