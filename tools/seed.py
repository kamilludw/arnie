"""Offline mixed compiler rebuild and independent stage-zero recovery drill."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import time



def verify(seed):
    expected = (seed / "SHA256SUMS").read_text().splitlines()
    names = ("driver.c", "scanner.c")
    if len(expected) != len(names):
        raise SystemExit("invalid seed manifest")
    for name, row in zip(names, expected):
        digest = hashlib.sha256((seed / name).read_bytes()).hexdigest()
        if row != f"{digest}  {name}":
            raise SystemExit(f"checksum mismatch: {name}")


def check(seed):
    from selfcheck import compare, outputs
    with tempfile.TemporaryDirectory() as directory:
        reference = None
        generator = "seed"
        for stage in ("seed", "rebuild", "fallback"):
            root = Path(directory, stage)
            root.mkdir()
            for name in ("Makefile", "VERSION"):
                shutil.copy2(name, root)
            for name in ("src", "examples", "tools"):
                shutil.copytree(name, root / name)
            if stage == "seed":
                shutil.copytree(seed, root / "seed")
            if stage == "fallback":
                generator = "build/bootstrap"
            start = time.monotonic()
            subprocess.run(["make", "-s", "build/arnie", f"GENERATOR={generator}"],
                           cwd=root, check=True)
            elapsed = time.monotonic() - start
            exe = root / "build/arnie"
            if (root / "build/bootstrap").exists() != (stage == "fallback"):
                raise SystemExit(f"unexpected stage zero selection: {stage}")
            print(stage, f"{elapsed:.3f}s", exe.stat().st_size, "bytes", flush=True)
            data = outputs(root)
            if reference is None:
                reference = data
            else:
                compare(reference, data)
            generator = "../seed/build/arnie"
        print(f"Matched {len(reference)} artifacts across all three builds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("verify", "check"))
    parser.add_argument("seed", type=Path)
    args = parser.parse_args()
    verify(args.seed)
    if args.action == "check":
        check(args.seed)
