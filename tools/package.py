"""Bundle the production compiler for the supported Apple silicon target."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def package(dist):
    compiler = Path("build/arnie")
    version = Path("VERSION").read_text().strip()
    identity = subprocess.check_output([compiler, "--version"], text=True)
    if identity != f"arnie {version} arm64-apple-macos15.0\n":
        sys.exit("compiler version or target mismatch")
    name = f"arnie-{version}-macos-arm64"
    dist.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as directory:
        stage = Path(directory)
        contents = stage / name
        contents.mkdir()
        shutil.copy(compiler, contents / "arnie")
        shutil.copyfile("tools/manage.py", contents / "manage.py")
        shutil.copyfile("examples/distribution/hello.arn", contents / "hello.arn")
        (contents / "digest").write_text(sha256((contents / "arnie").read_bytes()).hexdigest() + "\n")
        for kind in ("gztar", "zip"):
            archive = Path(shutil.make_archive(str(stage / name), kind, stage, name))
            checksum = stage / (archive.name + ".sha256")
            checksum.write_text(f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
            archive.replace(dist / archive.name)
            checksum.replace(dist / checksum.name)


if __name__ == "__main__":
    package(Path(sys.argv[1]).resolve())
