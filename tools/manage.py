"""Manage one hard link from a private bin directory to this unpacked compiler."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys


def manage(action, directory):
    package = Path(__file__).resolve().parent
    source = package / "arnie"
    target = directory / "arnie"
    if directory.samefile(package):
        raise ValueError("choose a bin directory outside the package")
    info = source.lstat()
    if not stat.S_ISREG(info.st_mode) or not os.access(source, os.X_OK):
        raise ValueError("expected an executable package file")
    if sha256(source.read_bytes()).hexdigest() != (package / "digest").read_text().strip():
        raise ValueError("compiler contents have changed")
    receipt = package / ".installed"
    parent = directory.stat()
    identity = json.dumps([str(directory.resolve()), parent.st_dev, parent.st_ino, info.st_ino])
    if action == "install":
        with receipt.open("x") as record:
            try:
                record.write(identity)
                record.flush()
                os.link(source, target)
            except OSError:
                receipt.unlink()
                raise
    elif (stat.S_ISREG(receipt.lstat().st_mode) and receipt.read_text() == identity
          and os.path.samestat(info, target.lstat())):
        target.unlink()
        receipt.unlink()
    else:
        raise ValueError("destination does not belong to this package")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("install", "remove"):
        sys.exit("usage: manage.py install|remove BIN_DIRECTORY")
    try:
        manage(sys.argv[1], Path(sys.argv[2]))
    except (ValueError, OSError) as error:
        sys.exit(f"arnie: {error}")
