"""Check literal decoding, format stability and generated code."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "


def reject(source, message):
    path.write_bytes(source)
    bad = subprocess.run([compiler, "check", path], capture_output=True)
    assert bad.returncode == 1 and message in bad.stderr, bad


def check(source, expected, mode="emit-c"):
    path.write_text(source)
    formatted = subprocess.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, mode, path])
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", executable],
                   input=c, check=True)
    run = subprocess.run([executable], capture_output=True, check=True)
    assert run.stdout == expected and not run.stderr, run
    return c


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "quote.arn"
    executable = path.with_suffix("")
    zero = entry + r'"a\012{42}\0z\\0"' + "\n"
    expected = b"a\x001242\x00z\\0\n"
    check(zero, expected)
    if "--ir" in sys.argv:
        check(zero, expected, "emit-ir")
    reject((entry + '"a\x00z"\n').encode(), b"E001")
    reject((entry + '"a\\1z"\n').encode(), b"E006")
    reject(b'COME OVER AND FIND OUT "test\\0name"\n    TALK TO THE HAND 1\n', b"E006")
