"""Check transitive, unimported dependencies and provenance."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import json
import sys

compiler = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "arnie.mod").write_text("module APP\nrequire OUTER >=0.0.0 <1.0.0\n")
    (root / "main.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    for name in ["OUTER", "INNER"]:
        package = root / "registry" / name / "0.0.0"
        package.mkdir(parents=True)
        requires = "require INNER >=0.0.0 <1.0.0\n" if name == "OUTER" else ""
        (package / "arnie.mod").write_text(f"module {name}\n{requires}")
        (package / "empty.arn").write_bytes(b"\n")
        (package / "other").write_bytes(b"ignored")

    def reject(*args):
        result = run([compiler, *args], capture_output=True)
        assert result.returncode in (1, 2) and result.stderr, result

    reject("vendor", root)
    vendor = root / "arnie.vendor"
    assert not vendor.exists()
    run([compiler, "lock", root], check=True)
    run([compiler, "vendor", root], check=True)
    (root / "registry").rename(root / "away")
    source = vendor / "INNER/0.0.0/empty.arn"
    assert not source.with_name("other").exists()
    for operand in [root, root / "main.arn"]:
        run([compiler, "check", operand], check=True)
        reject("build", operand, "-o", source)
        assert source.read_bytes() == b"\n"
        source.write_bytes(b"\n\n")
        reject("check", operand)
        source.write_bytes(b"\n")
        if "--manifest" in sys.argv:
            result = run([compiler, "build", operand, "-o", root / "app", "--manifest"],
                         capture_output=True, check=True)
            inputs = json.loads(result.stdout)["inputs"]
            assert "arnie.vendor/INNER/0.0.0/arnie.mod" in inputs and "arnie.lock" in inputs
