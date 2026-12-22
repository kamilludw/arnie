"""Compare against an independent default build, including under make sanitize."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def observe(*args):
    p = subprocess.run([compiler, "provenance", *args], capture_output=True, timeout=90)
    return p.returncode, p.stdout, p.stderr


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder) / "clean release"
    shutil.copytree("src", root / "src")
    (root / "tools").mkdir()
    for name in ("Makefile", "VERSION", "tools/migrate_names.py"):
        shutil.copyfile(name, root / name)
    env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "DEVELOPER_DIR", "SDKROOT") if k in os.environ}
    subprocess.run(["make", "-s", "CC=clang"], cwd=root, env=env, check=True)
    expected = {p.name: sha256(p.read_bytes()).hexdigest() for p in (root / "build").iterdir()
                if p.name in ("bootstrap", "arnie", "driver.c", "scanner.c")}
    stale = root / "build/arnie"
    stale.write_bytes(b"stale")
    status, out, err = observe(root)
    assert status == 0 and not err, err
    assert stale.read_bytes() == b"stale"
    data = json.loads(out)
    assert data["artifacts"] == {"build/" + name: digest for name, digest in expected.items()}
    report = root / "expected.json"
    verify = (root, "--verify", report)
    report.write_bytes(b"")
    status, out2, err = observe(*verify)
    assert status == 2 and not out2 and err.startswith(b"provenance:")
    report.write_bytes(out)
    with (root / "src/driver.h").open("a") as f:
        f.write("\n")
    assert observe(*verify) == (1, b"", b"provenance mismatch: inputs\n")
    assert observe(root, "--verify")[0] == 2
    assert observe(root, "--verify", "")[0] == 2
