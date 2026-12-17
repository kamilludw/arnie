"""Build a separate uppercase stage zero from handwritten C and runtime headers."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "tools/target"


def build(output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        src = tree / "src"
        src.mkdir()
        for path in (ROOT / "Makefile", ROOT / "VERSION", ROOT / "src/arnie.c",
                     ROOT / "src/embed.awk", *(ROOT / "src").glob("*.h")):
            shutil.copyfile(path, tree / path.relative_to(ROOT))
        for path in [OVERLAY / "exact.h", *OVERLAY.glob("fallback*.h")]:
            shutil.copyfile(path, src / path.name)
        keywords = json.loads((ROOT / "docs/keywords.json").read_text())
        (src / "keywords.inc").write_text("".join(json.dumps(k["keyword"]) + ",\n" for k in keywords))
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "fallback.patch"],
                       cwd=src, check=True)
        subprocess.run(["make", "-s", "build/bootstrap"], cwd=tree, check=True)
        with output.open("xb") as dest:
            dest.write((tree / "build/bootstrap").read_bytes())
        output.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", required=True, type=Path, help="new executable path")
    try:
        build(parser.parse_args().o)
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")
