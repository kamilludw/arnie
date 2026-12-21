"""The manifest must identify the same deployment target as the linker."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as directory:
    target = "arm64-apple-macos15.0"
    report = json.loads(subprocess.check_output([
        sys.argv[1], "build", "examples/hello.arn", "-o", Path(directory) / "hello", "--manifest"
    ]))
    assert report["target"] == target, report
    assert report["toolchain"]["flags"][:2] == ["-target", target], report
