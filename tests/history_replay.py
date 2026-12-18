"""Replay every original milestone with its published compiler operand."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys


def replay(tree):
    # Preserve the special compiler operands from the ordinary test target.
    commands = re.findall(r'^\tsh (tests/milestones/\S+\.sh) "\$\(CURDIR\)/(build/\w+)"$',
                          (tree / "Makefile").read_text(), re.M)
    operands = dict(commands)
    scripts = sorted((tree / "tests/milestones").glob("*.sh"),
                     key=lambda path: tuple(map(int, path.stem.split("."))))
    seen = {}
    for script in scripts:
        name = script.relative_to(tree).as_posix()
        compiler = operands.get(name, "build/arnie")
        data = script.read_bytes()
        result = subprocess.run(["sh", name, tree / compiler], cwd=tree, timeout=120,
                                stdout=sys.stderr, stderr=sys.stderr)
        if result.returncode:
            raise ValueError((name, compiler, result.returncode))
        if script.read_bytes() != data:
            raise ValueError(("script changed", name))
        seen[name] = {"compiler": compiler, "sha256": hashlib.sha256(data).hexdigest()}
    if not seen or operands.keys() - seen.keys():
        raise ValueError("incomplete milestone inventory")
    return seen
