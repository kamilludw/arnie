"""Exercise project asset snapshots on either native compiler."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

compiler = Path(sys.argv[1]).resolve()
source = """IT'S SHOWTIME
    STAY HERE DATA = bytes.asset(string.concat("sub/", "icon"))
    WHAT IF THIS IS A DREAM DATA != NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
        TALK TO THE HAND bytes.at(DATA, 1)
    TALK TO THE HAND bytes.asset("missing") == NO CHANCE
    STAY HERE EMPTY = bytes.asset("empty")
    WHAT IF THIS IS A DREAM EMPTY != NO CHANCE
        TALK TO THE HAND bytes.length(EMPTY)
"""
manifest = "module DEMO\nasset sub/icon\nasset empty\n"


def run(*args, error=None):
    p = subprocess.run([compiler, *args], cwd=root, capture_output=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, (args, p)
    else:
        assert p.returncode == 0 and not p.stderr, (args, p)
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    reports = []
    for name in ("first", "second"):
        root = base / name
        (root / "sub").mkdir(parents=True)
        mod = root / "arnie.mod"
        main = root / "main.arn"
        data = root / "sub/icon"
        app = root / "app"
        mod.write_text(manifest)
        main.write_text(source)
        data.write_bytes(b"\x00\xff")
        (root / "empty").touch()
        run("fmt", "main.arn", "--check")
        if "--bootstrap" in sys.argv:
            report = run("emit-c", ".")
            run("build", ".", "-o", "app")
        else:
            report = run("build", ".", "-o", "app", "--manifest")
            assert json.loads(report)["inputs"]["sub/icon"] == hashlib.sha256(data.read_bytes()).hexdigest()
        reports.append(report)
        data.unlink()
        assert subprocess.check_output([app]) == b"2\n255\nAFFIRMATIVE\n0\n"
    assert reports[0] == reports[1]
    flags = ("--cache", "cache")
    for value in (254, 253):
        data.write_bytes(bytes([0, value]))
        assert run("explain", ".", *flags) == b"miss root\n"
        run("build", ".", "-o", "app", *flags)
        assert run("explain", ".", *flags) == b"hit root\n"
        assert subprocess.check_output([app]) == f"2\n{value}\nAFFIRMATIVE\n0\n".encode()
    if "--bootstrap" not in sys.argv:
        (root / "saved").write_bytes(report)
        run("build", ".", "-o", "app", "--verify-manifest", "saved", error=b"manifest mismatch: inputs")
    main.write_text(source.replace('bytes.asset("empty")', 'bytes.asset(1)'))
    run("check", ".", error=b"E010")
    main.write_text(source)
    (root / "link").symlink_to(base / "first")
    (root / "alias").symlink_to(base / "first/empty")
    for path in ("/etc/passwd", "../first/empty", "link/empty", "alias", "sub",
                 "sub//icon", "./empty", "absent", "empty\nasset empty", "bad*"):
        mod.write_text("module DEMO\nasset " + path + "\n")
        run("check", ".", error=b"E007")
    mod.write_text(manifest)
    for size in (2, 16384, 1048576):
        data.write_bytes(b"\x00\xff" * (size // 2))
        start = time.monotonic()
        run("build", ".", "-o", "app")
        elapsed = time.monotonic() - start
        assert subprocess.check_output([app]) == f"{size}\n255\nAFFIRMATIVE\n0\n".encode()
        if "--measure" in sys.argv:
            print(size, round(elapsed, 3), app.stat().st_size)
    (root / "empty").write_bytes(b"x")
    run("check", ".", error=b"E008")

example = Path("examples/assets").resolve()
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/assets/main.txt").read_bytes()
