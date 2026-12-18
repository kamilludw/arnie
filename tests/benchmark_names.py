"""Exercise both fixture grammars with real compilers and all timed tasks."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
from tools import bench


def exercise(test, legacy, upper):
    tasks = {"check_500", "check_1000", "check_2000", "check_4000",
             "format_4000", "native_build", "runtime"}
    original, expected = bench.kernel(3000000)
    fixtures = {
        "kernel.arn": original,
        **{f"names-{n}.arn": bench.names(n) for n in (500, 1000, 2000, 4000)},
    }
    for n in (500, 1000, 2000, 4000):
        test.assertEqual(bench.names(n, "legacy"), fixtures[f"names-{n}.arn"])
        test.assertEqual(bench.names(n, "uppercase"), fixtures[f"names-{n}.arn"].upper())
    test.assertEqual(bench.kernel(3000000, "legacy"), (original, expected))
    test.assertEqual(bench.kernel(3000000, "uppercase"), (original.upper(), expected))
    for generate in (bench.names, bench.kernel):
        with test.assertRaises(ValueError):
            generate(1, "unknown")
    hashes = {mode: {name: hashlib.sha256((source.upper() if mode == "uppercase" else source).encode()).hexdigest()
                     for name, source in fixtures.items()} for mode in ("legacy", "uppercase")}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.arn"
        for compiler, wrong in ((upper, original), (legacy, original.upper())):
            path.write_text(wrong)
            result = subprocess.run([compiler, "check", path], capture_output=True, timeout=60)
            test.assertEqual((result.returncode, result.stdout), (1, b""))
            test.assertIn(b"E004", result.stderr)
    for first, second in (("uppercase", "legacy"), ("legacy", "uppercase")):
        modes = {"candidate": first, "baseline": second}
        tools = {"legacy": Path(legacy).resolve(), "uppercase": Path(upper).resolve()}
        with tempfile.TemporaryDirectory() as tmp:
            reports = bench.measure({key: tools[mode] for key, mode in modes.items()}, Path(tmp), 5, modes)
        for role, mode in modes.items():
            report = reports[role]
            test.assertEqual(report["grammar"], mode)
            test.assertEqual(report["source_sha256"], hashes[mode])
            test.assertEqual(set(report["timings"]), tasks)
            for row in report["timings"].values():
                test.assertEqual(len(row["samples_ms"]), 5)
                test.assertEqual(row, bench.stats(row["samples_ms"]))
            for key in ("compiler_bytes", "generated_c_bytes", "native_bytes", "doubling_ratio",
                        "check_4000_peak_rss_bytes", "runtime_peak_rss_bytes"):
                test.assertGreater(report[key], 0)
