"""Rehearse native package replacement in a disposable home on macOS ARM64."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def package(source, dist):
    version = (source / "VERSION").read_text().strip()
    subprocess.run(["make", "-s", "-C", source, "package", f"DIST={dist}"], check=True)
    return version


def rehearse(home, suffix, previous, candidate):
    env = dict(HOME=str(home), TMPDIR=str(home), PATH="/usr/bin:/bin")

    def run(*args, cwd=home, status=0, output=b"", diagnostic=b""):
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=60)
        if (result.returncode != status or result.stdout != output
                or (diagnostic not in result.stderr if diagnostic else result.stderr)):
            raise RuntimeError(result)

    for version in (previous, candidate):
        archive = f"arnie-{version}-macos-arm64.{suffix}"
        run("shasum", "-a", "256", "-c", archive + ".sha256", cwd=home.parent,
            output=f"{archive}: OK\n".encode())
        run("tar", "-xf", "../" + archive)

    def manage(version, action, **options):
        run("python3", "-I", f"arnie-{version}-macos-arm64/manage.py", action, "bin", **options)

    def smoke(version):
        run("bin/arnie", "--version", output=f"arnie {version} arm64-apple-macos15.0\n".encode())
        run("bin/arnie", "build", "hello.arn", "-o", "app")
        run("./app", output=b"Ready\n")

    (home / "bin").mkdir()
    (home / "hello.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND \"Ready\"\n")
    manage(candidate, "install")
    smoke(candidate)
    manage(candidate, "remove")
    manage(previous, "install")
    manage(candidate, "install", status=1, diagnostic=b"File exists")
    smoke(previous)
    manage(previous, "remove")
    manage(candidate, "install")
    smoke(candidate)
    run("bin/arnie", "build", "hello.arn", "-o", "bin/arnie",
        status=2, diagnostic=b"invalid output path")
    manage(candidate, "remove")
    manage(previous, "install")
    smoke(previous)
    manage(previous, "remove")
    if (home / "bin/arnie").exists() or list(home.glob("*/.installed")):
        raise RuntimeError("installation survived removal")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        dist = Path(directory)
        previous = package(Path(sys.argv[1]), dist)
        candidate = package(Path.cwd(), dist)
        if previous == candidate:
            sys.exit("expected two different releases")
        for suffix in ("tar.gz", "zip"):
            start = time.monotonic()
            with tempfile.TemporaryDirectory(dir=dist) as home:
                rehearse(Path(home), suffix, previous, candidate)
            print(f"{suffix} clean install, collision, upgrade and rollback passed "
                  f"in {time.monotonic() - start:.3f}s")
