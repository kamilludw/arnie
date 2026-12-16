"""Reject stale, partial or unrelated evidence before releasing."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import macos

SHA = "a"*40

class MacChecks(unittest.TestCase):
    def test_native_host(self):
        self.assertTrue(macos.supported("Darwin", "arm64"))
        self.assertFalse(macos.supported("Linux", "arm64"))
        self.assertFalse(macos.supported("Darwin", "x86_64"))

    def test_promotion(self):
        good = [dict(context="arnie/mac/"+k, state="success", sha=SHA,
                     creator=dict(id=75494799)) for k in ("verify","sanitize","replay","performance")]
        macos.authorize(SHA,SHA,good)
        bad = [good[:-1]]
        for edit in (dict(state="pending"),dict(state="failure"),dict(creator=dict(id=1)),dict(sha="b"*40)):
            bad.append([dict(good[0],**edit)]+good[1:])
        bad.append([dict(good[0],state="failure")]+good)
        for rows in bad:
            with self.assertRaises(ValueError):
                macos.authorize(SHA,SHA,rows)
        with self.assertRaises(ValueError):
            macos.authorize(SHA,"b"*40,good)

    def test_no_fork_jobs_on_local_host(self):
        workflow=Path(".github/workflows/bootstrap.yml").read_text()
        for item in ("self-hosted", "ubuntu-", "pull_request_target", "push:", "contents: write"):
            self.assertNotIn(item,workflow)
        self.assertIn("pull_request:",workflow)
        self.assertIn("runs-on: macos-15",workflow)

    def test_reports(self):
        good={"commit":SHA,"system":"Darwin","arch":"arm64","reports":{"candidate":{"timings":{"runtime":1}},"baseline":{"timings":{"runtime":2}}}}
        macos.validate_report(SHA,good)
        for edit in (dict(commit="b"*40),dict(system="Linux"),dict(reports={})):
            with self.assertRaises(ValueError):
                macos.validate_report(SHA,dict(good,**edit))
