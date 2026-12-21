"""Record native build inputs and artifacts or check an existing build."""
import hashlib
import json
import os
import subprocess
import sys


def digest(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(65536), b""):
        h.update(block)
    return h.hexdigest()


def file_hash(path):
    with open(path, "rb") as stream:
        return digest(stream)


def cc(option):
    out = subprocess.check_output(["cc", option], stdin=subprocess.DEVNULL)
    return out.decode().splitlines()[0]


def main(version, root, executable, expected, library, target, optimization, *files):
    report = {
        "schema": 1,
        "target": target,
        "toolchain": {"arnie": version, "cc": cc("--version"),
                      "flags": ["-target", target, "-std=c17", optimization, "-x", "c"] + library.split()},
        "inputs": {os.path.relpath(path, root): file_hash(path) for path in files},
        "artifacts": {"c": digest(sys.stdin.buffer), "executable": file_hash(executable)},
    }
    encoded = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if not expected:
        sys.stdout.buffer.write(encoded)
        return 0
    with open(expected, "rb") as stream:
        raw = stream.read()
    previous = json.loads(raw)
    if raw != encoded:
        field = next((k for k in report if isinstance(previous, dict)
                      and previous.get(k) != report[k]), "format")
        print("manifest mismatch:", field, file=sys.stderr)
        return 1
    return 0


try:
    sys.exit(main(*sys.argv[1:]))
except (OSError, ValueError, IndexError, subprocess.CalledProcessError) as error:
    print("manifest:", error, file=sys.stderr)
    sys.exit(2)
