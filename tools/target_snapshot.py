"""Verify a pinned review from the trusted checkout, never from a snapshot."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REVIEW = "tools/target/snapshot.json"
REVIEW_SHA256 = "6459b36cfa5721f67255d54762d88f56cbfa2bf3e51c5108e1e70daa7147f094"


def checked(path, digest):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"expected regular file: {path}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"unreviewed or stale input: {path}")
    return data


def review():
    return json.loads(checked(ROOT / REVIEW, REVIEW_SHA256))


def inventory(root, hashes, *, exact=False):
    # The names come only from the pinned review. Compare directory entries
    # explicitly even on case-insensitive filesystems.
    directories = {}
    for name in hashes:
        path = Path(name)
        for parent in path.parents:
            directories.setdefault(parent, set()).add(path.relative_to(parent).parts[0])
    for parent in sorted(directories, key=lambda p: len(p.parts)):
        base = root / parent
        if not stat.S_ISDIR(base.lstat().st_mode):
            raise ValueError(f"expected directory: {base}")
        actual = set(os.listdir(base))
        expected = directories[parent]
        if expected - actual:
            raise ValueError(f"missing reviewed input: {base / min(expected - actual)}")
        if exact and actual - expected:
            raise ValueError(f"unexpected entry: {base / min(actual - expected)}")
    return {name: checked(root / name, digest) for name, digest in hashes.items()}


def write_new(dest, files):
    dest.mkdir()
    for name, data in files.items():
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as out:
            out.write(data)


def export(output, choices, overlay, stage):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    manifest = review()
    try:
        data = checked(choices, manifest["choices"])
    except (OSError, ValueError) as error:
        raise ValueError(f"invalid scanner choices: {error}") from error
    inventory(ROOT, manifest["export"])
    # The scanner overlay selects syntax files by glob. Reject additional
    # matches before touching the patch tool, even if their contents are empty.
    for path in (ROOT / "src/syntax").glob("*.arn"):
        if path.relative_to(ROOT).as_posix() not in manifest["export"]:
            raise ValueError(f"unreviewed syntax source: {path}")
    inventory(ROOT, manifest["recovery"])
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        approved = work / "choices.json"
        approved.write_bytes(data)
        overlay(work)
        staged = work / "staged"
        stage(work, staged, approved)
        files = inventory(staged, manifest["sources"], exact=True)
        write_new(output, files)


def verify(source):
    manifest = review()
    kit = inventory(ROOT, manifest["recovery"])
    files = inventory(source, manifest["sources"], exact=True)
    return kit, files


def recover_verified(source, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    parent = output.parent.resolve(strict=True)
    if not parent.is_dir():
        raise NotADirectoryError(f"expected output directory: {parent}")
    # resolve() can retain a case alias on a case-insensitive volume.
    if any(directory.samefile(source) for directory in (parent, *parent.parents)):
        raise ValueError("keep the output outside the source snapshot")
    kit, files = verify(source)
    # Compile only private copies of the bytes that actually passed review.
    with tempfile.TemporaryDirectory() as tmp:
        checkout, roots = Path(tmp) / "checkout", Path(tmp) / "sources"
        write_new(checkout, kit)
        write_new(roots, files)
        subprocess.run([sys.executable, "-I", "-B", checkout / "tools/target_c.py",
                        "--recover", roots, "-o", parent / output.name], cwd=checkout, check=True)
