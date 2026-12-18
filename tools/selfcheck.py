"""Rebuild the mixed Arnie/C compiler from the frozen 0.22.1 bootstrap."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

BASE = "8705de5c74cd2b78f94ad93d5badcd33efdb071a"


def compare(left, right):
    for name in sorted(left.keys() | right.keys()):
        if left.get(name) != right.get(name):
            raise ValueError(f"fixed point mismatch: {name}")


def outputs(root):
    def run(*args, status=0):
        result = sp.run(["build/arnie", *args], cwd=root, capture_output=True, timeout=60)
        if result.returncode != status or (result.stdout if status else result.stderr):
            raise ValueError(f"{args}: {result.returncode}, {result.stderr!r}")
        return result.stderr if status else result.stdout

    data = {}
    for unit, mode in (("scanner", "emit-c"), ("driver", "driver-c")):
        name = unit + ".c"
        data[name] = (root / "build" / name).read_bytes()
        compare({name: data[name]}, {name: run(mode, f"src/{unit}.arn")})
        print(name, len(data[name]), hashlib.sha256(data[name]).hexdigest(), flush=True)
    for path in sorted((root / "examples").glob("*.arn")):
        source = str(path.relative_to(root))
        data[source] = run("emit-c", source)
        if not data[source]:
            raise ValueError(f"empty C for {source}")
    for name, body, code in (("unknown", "TALK TO THE HAND missing", "E007"),
                             ("type", "STAY HERE x: int = NEGATIVE", "E010")):
        source = name + ".arn"
        (root / source).write_text("IT'S SHOWTIME\n    " + body + "\n")
        diagnostic = json.loads(run("check", source, "--json", status=1))
        if diagnostic["code"] != code or diagnostic["line"] != 2:
            raise ValueError(diagnostic)
        data[name + ".json"] = json.dumps(diagnostic, sort_keys=True).encode()
    return data


def main():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp, "0")
        base.mkdir()
        archive = sp.check_output(["git", "archive", BASE])
        sp.run(["tar", "-xf", "-"], cwd=base, input=archive, check=True)
        sp.run(["make", "build/bootstrap"], cwd=base, check=True)

        source = Path(tmp, "source")
        inventory = Path(".compatibility-inputs")
        names = inventory.read_text() if inventory.exists() else sp.check_output(["git", "ls-files", "-z"]).decode()
        for name in names.split("\0")[:-1]:
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(name, dest)

        generator = "../0/build/bootstrap"
        stages = []
        for i in range(1, 4):
            root = Path(tmp, str(i))
            shutil.copytree(source, root)
            sp.run(["make", f"GENERATOR={generator}", "build/arnie"], cwd=root, check=True)
            generator = f"../{i}/build/arnie"
            if i >= 2:
                stages.append(root)

        left, right = map(outputs, stages)
        compare(left, right)
        print(f"Matched {len(left)} artifacts", flush=True)
        for root in stages:
            print("Verifying stage", root.name, flush=True)
            sp.run(["make", "-o", "build/arnie", "verify"], cwd=root, check=True)


if __name__ == "__main__":
    main()
