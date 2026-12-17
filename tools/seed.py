"""Check the pinned release seed before compiling either translation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

roots = ("scanner", "driver")
seed = Path("seed")


def manifest():
    data = {
        "generator": "0.23.15",
        "translations": 2,
        "revision": "6db3b0a574615f95790b1205f7d9f46c6bd88ff5",
        "source_revision": "fbaef8606df265bb555265e0fefdb7dbdfaa2887",
        "target": "macOS ARM64, C17, POSIX",
        "sha256": {name: hashlib.sha256((seed / name).read_bytes()).hexdigest()
                   for name in ("scanner.c", "driver.c")},
    }
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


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
