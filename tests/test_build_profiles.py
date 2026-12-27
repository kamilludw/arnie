"""Exercise corpus scheduling without invoking a system compiler."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import threading
import unittest

import build_profiles as runner


class Corpus(unittest.TestCase):
    def test_child_environment_example_uses_only_fixture_settings(self):
        source = Path("examples/processes/inherit.arn")
        success = (0, b"", b"")
        error = (1, b"", b"diagnostic")
        calls = []

        def observe(*cmd, **kwargs):
            calls.append(kwargs.get("env"))
            return error if "run" in cmd else success

        self.addCleanup(setattr, runner, "observe", runner.observe)
        runner.observe = observe
        for result in (success, error):
            runner.compare_profile_runs(source, Path("build"), ["compiler"], result)
        self.assertEqual(calls, [{"ARNIE_SAMPLE": "spring"}] * 3)

    def exercise(self, failure=None):
        sources = [Path(f"examples/{n:02}.arn") for n in range(49)]
        sources.extend(map(Path, ["examples/cli/greet.arn", "src/scanner.arn", "tests/legacy/bad.arn"]))
        bad = sources[-1]
        error = (1, b"", b"diagnostic")
        success = (0, b"", b"")
        outputs = {}
        runs = []
        main = threading.current_thread()
        lock = threading.Lock()
        first = threading.Barrier(4, timeout=5)

        def observe(*cmd):
            if cmd[0] == runner.compiler:
                _, *flags, operation, source = cmd[:cmd.index("-o")] if "-o" in cmd else cmd
                self.assertEqual(flags, [] if source.parts[0] == "examples" else ["--legacy-names"])
                if operation == "run":
                    self.assertIs(threading.current_thread(), main)
                    self.assertEqual(source, bad)
                    runs.append((source, "run"))
                    return success if failure == "rejection" else error
                self.assertEqual(operation, "build")
                exe, mode = cmd[-2:]
                if failure is None and source in sources[:4] and mode == "--debug":
                    try:
                        first.wait()
                    except threading.BrokenBarrierError:
                        self.fail("the first four profile builds did not overlap")
                with lock:
                    self.assertNotIn(exe, outputs)
                    self.assertLess(sources.index(source), len(runs) // 2 + 4)
                    outputs[exe] = (source, mode)
                if source == sources[2] and mode == "--release":
                    if failure == "exception":
                        raise RuntimeError("worker failure")
                    if failure == "status":
                        return 2, b"", b""
                    if failure == "build":
                        return error
                return error if source == bad else success
            self.assertIs(threading.current_thread(), main)
            source, mode = outputs[cmd[0]]
            self.assertEqual(cmd[1:], ("examples/hello.arn",) if source.name == "scanner.arn" else ())
            runs.append((source, mode))
            if failure == "output" and source == sources[2] and mode == "--release":
                return 0, b"different", b""
            return (2, b"", b"") if source.name == "greet.arn" else success

        def files(folder, pattern):
            return [p for p in reversed(sources) if folder in p.parents]

        out = io.StringIO()
        self.addCleanup(setattr, Path, "rglob", Path.rglob)
        self.addCleanup(setattr, runner, "observe", runner.observe)
        Path.rglob, runner.observe = files, observe
        with tempfile.TemporaryDirectory() as root, redirect_stdout(out):
            runner.corpus(Path(root))
        self.assertEqual(runs, [(s, m) for s in sources[:-1] for m in runner.profiles] + [(bad, "run")])
        self.assertEqual(len(outputs), len(sources) * 2)
        self.assertIn("50/52", out.getvalue())
        self.assertTrue(out.getvalue().endswith("51 matching programs, 1 matching rejections\n"))

    def test_bounded_builds_and_ordered_runs(self):
        self.exercise()

    def test_failures_reach_caller(self):
        with self.assertRaisesRegex(RuntimeError, "worker failure"):
            self.exercise("exception")
        for fault in ("status", "build", "output", "rejection"):
            source = "bad.arn" if fault == "rejection" else "02.arn"
            with self.subTest(fault=fault), self.assertRaisesRegex(AssertionError, source):
                self.exercise(fault)

    def test_failed_batch_drains_before_removing_outputs(self):
        ready = threading.Event()
        finished = threading.Event()
        cleaned = threading.Event()
        cleanup = tempfile.TemporaryDirectory.cleanup

        def record_cleanup(folder):
            cleaned.set()
            cleanup(folder)

        def build(folder, source):
            if source.stem == "0":
                self.assertTrue(ready.wait(5))
                raise RuntimeError("first worker failed")
            ready.set()
            if not cleaned.wait(0.1):
                finished.set()

        self.addCleanup(setattr, tempfile.TemporaryDirectory, "cleanup", cleanup)
        self.addCleanup(setattr, runner, "compile_profiles", runner.compile_profiles)
        self.addCleanup(setattr, Path, "rglob", Path.rglob)
        tempfile.TemporaryDirectory.cleanup = record_cleanup
        runner.compile_profiles = build
        Path.rglob = lambda folder, pattern: [folder / "0.arn", folder / "1.arn"]
        with tempfile.TemporaryDirectory() as root, self.assertRaisesRegex(RuntimeError, "first worker"):
            runner.corpus(Path(root))
        self.assertTrue(finished.is_set(), "removed batch outputs while another build was running")
