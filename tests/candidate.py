"""Build three projects with the previous tool, the candidate and the previous tool again."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


def cli(tool, work):
    # The milestone checks the native program before probing formatter argument order.
    probe = subprocess.run(["sh", "tests/milestones/0.98.0.sh", tool], capture_output=True,
                           text=True, timeout=60)
    if probe.returncode == 1 and probe.stdout.startswith("RED: ") and not probe.stderr:
        return probe.stdout.strip()
    if probe.returncode or probe.stdout or probe.stderr:
        raise ValueError(probe)


def service(tool, work):
    subprocess.run([tool, "build", "examples/network/service.arn", "-o", work / "service"],
                   check=True, timeout=60)
    subprocess.run([sys.executable, Path("tests/service.py").resolve()], cwd=work,
                   stdout=subprocess.DEVNULL, check=True, timeout=60)


def compiler(tool, work):
    for name in ("Makefile", "VERSION", "tools/migrate_names.py"):
        (work / name).parent.mkdir(exist_ok=True)
        shutil.copy(name, work / name)
    shutil.copytree("src", work / "src")
    (work / "generator").symlink_to(tool)
    subprocess.run(["make", "-s", "GENERATOR=./generator --legacy-names", "build/arnie"],
                   cwd=work, check=True, timeout=180)
    rebuilt = work / "build/arnie"
    report = subprocess.check_output([rebuilt, "conformance", "--frozen", rebuilt],
                                     cwd=work, timeout=60)
    if json.loads(report) != {"suite": 1, "cases": 10, "divergences": []}:
        raise ValueError(report)


def exercise(stage, tool):
    outcomes = {}
    for project in (cli, service, compiler):
        start = time.monotonic()
        try:
            with tempfile.TemporaryDirectory() as directory:
                outcome = project(tool, Path(directory)) or "pass"
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            outcome = f"failed: {error}"
        outcomes[project.__name__] = outcome
        print(stage, project.__name__, f"{time.monotonic() - start:.3f}s", outcome, flush=True)
    return outcomes


if __name__ == "__main__":
    previous, candidate = (Path(arg).resolve() for arg in sys.argv[1:])
    before = exercise("previous", previous)
    current = exercise("candidate", candidate)
    after = exercise("rollback", previous)
    if (before != after or any(value.startswith("failed:") for value in before.values())
            or any(value != "pass" for value in current.values())):
        sys.exit(1)
