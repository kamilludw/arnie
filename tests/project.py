"""Exercise project checking with no driverCheck or code generation."""
import subprocess
import sys
import tempfile
from pathlib import Path

compiler = sys.argv[1]


def compare(path, valid, driver=False):
    def run(action):
        return subprocess.run([compiler, action, path], capture_output=True, timeout=40)

    ref = run("driver-c" if driver else "check")
    assert ref.returncode == int(not valid), ref
    action = "check-driver" if driver else "check-arnie"
    actual = run(action)
    assert actual.returncode == ref.returncode and not actual.stdout, actual
    if valid:
        assert not actual.stderr
    else:
        assert actual.stderr and run(action).stderr == actual.stderr, actual


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    for body in [
        "STAY HERE unused = 42",
        "STAY HERE x: int = NEGATIVE\n    TALK TO THE HAND x",
        "STAY HERE data, err = ioRead(\"x\")\n    TALK TO THE HAND data",
        "TALK TO THE HAND missing",
        "TALK TO THE HAND list.length(1)",
        "TALK TO THE HAND [1, NEGATIVE][0]",
        "TALK TO THE HAND 1 +",
        "STAY HERE x = 1\n    x += 2\n    TALK TO THE HAND x",
    ]:
        path.write_text("IT'S SHOWTIME\n    " + body + "\n")
        compare(path, False)
    for body in ["TALK TO THE HAND 1\n    TAKE IT BACK 1", "TAKE IT BACK f()"]:
        marker = "DO IT " if body.startswith("TAKE") else ""
        path.write_text(marker + "LEARN IT WELL f() int\n    " + body +
                        "\nIT'S SHOWTIME\n    TALK TO THE HAND f()\n")
        compare(path, False)
    (root / "helper.arn").write_text("LEARN IT WELL f(n: int) int\n    TAKE IT BACK n\n")
    for value, valid in [("1", True), ("NEGATIVE", False)]:
        path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND f(" + value + ")\n")
        compare(root, valid)

for example in sorted(Path("examples").glob("*.arn")):
    compare(example, True)
compare("src/driver.arn", True, True)
compare("src/scanner.arn", True)
