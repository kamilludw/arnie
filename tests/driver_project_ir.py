"""Translate both compiler roots with verified IR and exercise the linked driver."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0):
    result = subprocess.run(args, capture_output=True, timeout=120)
    assert result.returncode == status, (args, result.returncode, result.stderr[:500])
    assert not (result.stdout if status else result.stderr), (args, result.stderr[:500])
    return result.stderr if status else result.stdout


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    a = sys.argv[1]
    source = d / "sample.arn"
    source.write_text("""LEARN IT WELL driverMark() int
    TAKE IT BACK 9

LEARN IT WELL local() int
    TAKE IT BACK driverMark()

IT'S SHOWTIME
    TALK TO THE HAND local()
""")
    c = d / "sample.c"
    c.write_bytes(run(a, "driver-project-ir", source))
    run("cc", "-std=c17", c, "-o", d / "sample")
    assert run(d / "sample") == b"9\n"
