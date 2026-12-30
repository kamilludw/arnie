"""Native build priority, including aliases of a disposable compiler."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile


def check(compiler, root):
    shutil.copy(compiler, root / "compiler")
    os.link(root / "compiler", root / "installed")
    (root / "a.out").symlink_to("installed")
    odd = 'copy"\\\nλ'
    (root / odd).symlink_to("main.arn")
    (root / "loop").symlink_to("loop")
    source = root / "main.arn"
    stub = root / "cc"
    stub.write_text("#!/bin/sh\ntouch called\nexit 99\n")
    stub.chmod(0o755)
    blocked = dict(os.environ, PATH=str(root) + os.pathsep + os.environ["PATH"])

    def snapshot():
        return {p.name: (p.lstat().st_ino, p.lstat().st_mtime_ns,
                         os.readlink(p) if p.is_symlink() else p.read_bytes())
                for p in root.iterdir()}

    def reject(status, *args):
        before = snapshot()
        p = sp.run(["./compiler", *args], cwd=root, env=blocked, capture_output=True)
        assert p.returncode == status and not p.stdout, (args, p)
        assert before == snapshot(), args
        return p.stderr

    good = "IT'S SHOWTIME\n    STAY HERE COUNT: int = 7\n    TALK TO THE HAND COUNT\n"
    for bad in ("NEGATIVE", ")"):
        source.write_text(good.replace("7", bad))
        for flags in ([], ["--json"]):
            expected = reject(1, "check", source.name, *flags)
            for target in ("compiler", "installed", odd, "loop"):
                assert reject(1, "build", source.name, "-o", target, *flags) == expected

    source.write_text(good)
    for target, reason in (("a.out", "compiler"), ("compiler", "compiler"),
                           ("installed", "compiler"), (source.name, "input"),
                           (odd, "input"), ("loop", "invalid")):
        args = ["build", source.name]
        if target != "a.out":
            args += ["-o", target]
        assert reject(2, *args) == b"invalid output path or same file as source\n"
        err = reject(2, *args, "--json")
        assert err.count(b"\n") == 1 and err.endswith(b"\n"), err
        assert err.startswith(b"{"), err
        assert json.loads(err) == dict(version=2, code="InvalidOutput", output=target,
                                       reason=reason, suggestion="Choose a separate output file.")

    for flags in (["--json", "--json"], ["--release", "--json"], ["--json", "-o", "out"]):
        usage = reject(2, "build", source.name, *flags)
        assert usage.startswith(b"usage:") and b"build FILE [-o PATH] --json" in usage

    (root / "a.out").unlink()
    for args, target in [([], "a.out"), (["-o", "app"], "app"), (["-o", "--json"], "--json")]:
        shutil.copy(compiler, root / target)
        flags = [] if target == "--json" else ["--json"]
        result = sp.run(["./compiler", "build", source.name, *args, *flags],
                        cwd=root, capture_output=True, check=True)
        assert not result.stdout and not result.stderr
        assert sp.check_output([root / target]) == b"7\n"


for binary in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as directory:
        check(Path(binary).resolve(), Path(directory))
