"""Exercise the normal legacy grammar in a disposable source and seed tree."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import incremental
import recipe_links


class Incremental(unittest.TestCase):
    def test_legacy(self):
        review = json.loads(Path("tools/target/snapshot.json").read_bytes())
        names = [n for n in review["export"] if n.startswith("src/") and n.endswith(".arn")]
        self.assertEqual(len(names), 11)
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            for folder in ("src", "seed"):
                shutil.copytree(folder, tree / folder)
            (tree / "tools").mkdir()
            for name in ("Makefile", "VERSION", "tools/seed.py"):
                shutil.copyfile(name, tree / name)
            incremental.make(tree, "-s")
            incremental.check(tree, names)
            compiler = tree / "build/arnie"
            subprocess.run(["sh", Path("tests/milestones/0.24.0.sh").resolve(), compiler],
                           cwd=tree, check=True)
            result = subprocess.check_output([compiler, "run", Path("examples/namemode.arn").resolve()],
                                             cwd=tree)
            self.assertEqual(result, b"items 42\n")
            recipe_links.check(tree, tree / "seed", uppercase=False)
