"""Rebuild a trusted Arnie source release and compare canonical provenance."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


FLAGS = "-O2 -Wall -Wextra -Wpedantic"
ARTIFACTS = ("build/arnie", "build/bootstrap", "build/driver.c", "build/scanner.c")


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def stage(root, work):
    paths = [root / name for name in ("Makefile", "VERSION", "tools/migrate_names.py")]
    paths.extend(path for path in (root / "src").rglob("*")
                 if path.suffix in (".arn", ".c", ".h", ".awk", ".py"))
    inputs = {}
    for path in paths:
        name = path.relative_to(root)
        dest = work / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        raw = path.read_bytes()
        dest.write_bytes(raw)
        inputs[str(name)] = sha256(raw).hexdigest()
    return inputs


def rebuild(work, env, version, target):
    subprocess.run(["make", "-s", "CC=clang", "CFLAGS=" + FLAGS, "build/arnie"],
                   cwd=work, env=env, check=True, stdout=sys.stderr)
    for name in ("build/bootstrap", "build/arnie"):
        identity = subprocess.check_output([name, "--version"], cwd=work, env=env)
        if identity != f"arnie {version} {target}\n".encode():
            raise ValueError("unexpected identity for " + name)
    return {name: sha256((work / name).read_bytes()).hexdigest() for name in ARTIFACTS}


def main(target, source, expected):
    raw = Path(expected).read_bytes() if expected else None
    previous = json.loads(raw, parse_constant=reject_constant) if expected else None
    env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "DEVELOPER_DIR", "SDKROOT")
           if k in os.environ}
    env["LC_ALL"] = "C"
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        inputs = stage(Path(source), work)
        version = (work / "VERSION").read_text().strip()
        cc = subprocess.check_output(["clang", "--version"], env=env, text=True)
        report = {"schema": 1, "version": version, "target": target, "inputs": inputs,
                  "toolchain": {"cc": cc.splitlines()[0],
                                "flags": FLAGS.split() + ["-target", target, "-std=c17"]}}
        if expected:
            for field, value in report.items():
                if not isinstance(previous, dict) or previous.get(field) != value:
                    print("provenance mismatch:", field, file=sys.stderr)
                    return 1
        report["artifacts"] = rebuild(work, env, version, target)
    encoded = (json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if not expected:
        sys.stdout.buffer.write(encoded)
    elif raw != encoded:
        field = "artifacts" if previous.get("artifacts") != report["artifacts"] else "format"
        print("provenance mismatch:", field, file=sys.stderr)
        return 1
    return 0


try:
    sys.exit(main(*sys.argv[1:]))
except (OSError, ValueError, RecursionError, subprocess.CalledProcessError) as error:
    print("provenance:", error, file=sys.stderr)
    sys.exit(2)
