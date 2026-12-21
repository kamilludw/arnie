"""Measure ordinary and separately linked runtime calls on the release kernel."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.bench import kernel, run, stats

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source, expected = kernel(3_000_000, uppercase=True)
    (root / "kernel.arn").write_text(source)
    c = root / "kernel.c"
    c.write_bytes(subprocess.check_output([sys.argv[1], "emit-c", root / "kernel.arn"]))
    modes = {"embedded": [], "linked": ["-DARNIE_EXTERNAL_RUNTIME", "src/runtime.c"]}
    if "--lto" in sys.argv[2:]:
        modes["linked-lto"] = [*modes["linked"], "-flto"]
    samples = {name: [] for name in modes}
    for name, flags in modes.items():
        run(["cc", "-std=c17", "-target", "arm64-apple-macos15.0", "-O2",
             c, *flags, "-o", root / name], b"")
        run([root / name], expected)
    for trial in range(9):
        for name in (modes if trial % 2 == 0 else reversed(modes)):
            samples[name].append(run([root / name], expected))
    for name in modes:
        print(name, (root / name).stat().st_size, stats(samples[name]))
