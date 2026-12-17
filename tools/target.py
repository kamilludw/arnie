"""Build the opt-in target compiler from a temporary Arnie tree."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "tools/target"


def build(output):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        syntax = work / "syntax"
        syntax.mkdir()
        for path in (ROOT / "src/syntax").glob("*.arn"):
            shutil.copyfile(path, syntax / path.name)
        for name in ("scanner.arn", "inputs.h", "inventory.h"):
            shutil.copyfile(ROOT / "src" / name, work / name)
        shutil.copyfile(OVERLAY / "names.arn", syntax / "names.arn")
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "compiler.patch"],
                       cwd=work, check=True)
        with (work / "generated.c").open("wb") as code:
            subprocess.run([ROOT / "build/arnie", "emit-c", work / "scanner.arn"],
                           check=True, stdout=code)
        subprocess.run(["cc", "-std=c17", "-I", work, "-I", ROOT / "build",
                        OVERLAY / "main.c", "-o", work / "target"], check=True)
        with output.open("xb") as dest:
            dest.write((work / "target").read_bytes())
        output.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", required=True, type=Path, help="new executable path")
    args = parser.parse_args()
    try:
        build(args.o)
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")
