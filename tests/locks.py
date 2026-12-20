"""Verify the lock format independently with a transitive, multi-file package."""
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys

compiler = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as directory:
    root = Path(directory)
    lock = root / "arnie.lock"
    manifest = root / "arnie.mod"
    manifest.write_bytes(b"module APP\nrequire OUTER >=0.0.0 <1.0.0\n")
    (root / "main.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    expected = "root " + sha256(manifest.read_bytes()).hexdigest() + "\n"
    for name in ["OUTER", "INNER"]:
        package = root / "registry" / name / "0.0.0"
        package.mkdir(parents=True)
        requires = "require INNER >=0.0.0 <1.0.0\n" if name == "OUTER" else ""
        (package / "arnie.mod").write_text(f"module {name}\n{requires}")
        (package / "z.arn").write_bytes(b"\n")
        (package / "a.arn").write_bytes(b"\n\n")
        digest = sha256()
        for file in sorted(package.iterdir()):
            digest.update(file.name.encode() + b"\0")
            digest.update(sha256(file.read_bytes()).digest())
        expected += f"{name} 0.0.0 {digest.hexdigest()}\n"
    run([compiler, "lock", root], check=True)
    assert lock.read_bytes() == expected.encode()
    run([compiler, "check", root], check=True)
    for file in [manifest, package / "arnie.mod", package / "a.arn"]:
        original = file.read_bytes()
        if file == manifest:
            file.write_bytes(original.replace(b"APP", b"CHANGED"))
        elif file.name == "arnie.mod":
            file.write_bytes(original + b"require EXTRA >=0.0.0 <1.0.0\n")
        else:
            file.unlink()
        result = run([compiler, "check", root], capture_output=True)
        assert result.returncode == 1 and b"lock" in result.stderr, result
        assert expected.encode() == lock.read_bytes()
        file.write_bytes(original)

    # Removing the root manifest must not turn the lock into a build destination.
    manifest.unlink()
    for operand in [root, root / "main.arn"]:
        for args in [["check", operand], ["build", operand, "-o", lock]]:
            result = run([compiler, *args], capture_output=True)
            assert result.returncode == 1 and b"lockfile requires arnie.mod" in result.stderr, result
            assert lock.read_bytes() == expected.encode()
