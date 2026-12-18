"""Keep historical unittest summaries out of the outer discovery count."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import candidate_checkout as candidate


class Transcript(unittest.TestCase):
    def read(self, staged, outer, launcher="python3 -B tools/parallel.py "):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "root"
            for build in (tree / "build", tree / "compatibility/build"):
                build.mkdir(parents=True)
                for name in ("mixed", "arnie"):
                    (build / name).touch()
            (tree / "build/discovery.json").write_text(json.dumps({"passed": ["a", "b"]}))
            def summary(n):
                return f"Ran {n} tests in 1.000s\n\nOK"
            # Run an isolated, tiny make recipe. The intermediate summary
            # comes from a historical command such as tests/runtime_ir.py.
            lines = ["python3 tests/seed.py", f'sh tests/milestones/0.24.0.sh "{tree}/build/arnie"',
                     "python3 -B showcase/verify_report.py", "build/arnie check showcase/demo.arn",
                     "python3 -B tests/discovery_replay.py --assembled", summary(staged),
                     "/usr/bin/make -C compatibility test", "python3 tests/runtime_ir.py", summary(6),
                     "cd compatibility && " + launcher + "python3 -B -m unittest discover -s tests -p 'test_*.py'",
                     summary(outer), "python3 tools/release.py"]
            (tree / "output").write_text("\n".join(lines) + "\n")
            (tree / "Makefile").write_text("verify:\n\t@cat output\n")
            with patch.object(candidate.history_replay, "check_fresh"), patch.object(candidate.history_replay, "controls"):
                return candidate.verify_root(tree, ["a", "b", "c"], ["python3 tests/runtime_ir.py"])

    def test_extra_summary(self):
        self.assertEqual(self.read(2, 3)["outer"], 3)

    def test_old_recipe(self):
        with self.assertRaisesRegex(ValueError, "discovery command"):
            self.read(2, 3, launcher="")

    def test_count_mismatch(self):
        for pair in ((1, 3), (2, 1), (3, 2)):
            with self.assertRaisesRegex(ValueError, "incomplete discovery"):
                self.read(*pair)


if __name__ == "__main__":
    unittest.main()
