"""Check the pinned release seed before compiling either translation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

roots = ("scanner", "driver")
seed = Path("seed")


from reviewed_seed import manifest


def translate(compiler):
    result = {}
    for root, action in zip(roots, ("emit-c", "driver-c")):
        result[root] = subprocess.check_output([compiler, action, f"src/{root}.arn"])
    return result


if __name__ == "__main__":
    metadata = seed / "manifest.json"
    if metadata.read_bytes() != manifest().encode():
        sys.exit("seed manifest mismatch")
    if len(sys.argv) == 3:
        units = translate(sys.argv[1])
        for root, content in units.items():
            Path(sys.argv[2], root + ".c").write_bytes(content)
    elif len(sys.argv) == 2:
        if translate(sys.argv[1]) != {r: Path("build/stage", r + ".c").read_bytes() for r in roots}:
            sys.exit("self-hosted translations differ")
