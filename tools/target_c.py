"""Build a separate uppercase stage zero from handwritten C and runtime headers."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "tools/target"


def uppercase_version():
    """Use one grammar identity for stage zero and every translated host."""
    return (ROOT / "VERSION").read_text().strip() + "+names.uppercase"


def recover(tree, roots):
    """Bootstrap both trusted roots, then require a second self-translation."""
    src = tree / "src"
    for name in ("independent.c", "conformance.py", "manifest.py", "parity.py"):
        shutil.copyfile(ROOT / "src" / name, src / name)
    subprocess.run(["make", "-s", "build/conformance.inc", "build/manifest.inc", "build/parity.inc"],
                   cwd=tree, check=True)
    subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "inventory.patch"],
                   cwd=src, check=True)
    compiler = tree / "build/bootstrap"
    units = [("scanner", "emit-c", ["-Dmain=arnie_tokens"]),
             ("driver", "driver-c", ["-include", src / "native.h", "-Dmain=arnie_driver"])]
    # Stage zero is handwritten and produces different C. Compare the next
    # two generations, each emitted by a compiler with both Arnie roots.
    previous = {}
    for stage in range(3):
        objects = []
        for stem, action, flags in units:
            source = roots / (stem + ".arn")
            code = subprocess.check_output([compiler, action, source])
            if stage == 2:
                if code != previous[stem]:
                    raise ValueError(f"{stem} translation did not reproduce")
                continue
            previous[stem] = code
            c = tree / (stem + ".c")
            c.write_bytes(code)
            objects.append(c.with_suffix(".o"))
            subprocess.run(["cc", "-std=c17", *flags, "-c", c, "-o", objects[-1]], check=True)
        if stage != 2:
            compiler = tree / f"linked-{stage}"
            subprocess.run(["cc", "-std=c17", "-DARNIE_UPPERCASE", src / "independent.c", *objects, "-o", compiler],
                           check=True)
    return compiler


def build(output, roots=None):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        src = tree / "src"
        src.mkdir()
        for path in (ROOT / "Makefile", ROOT / "src/arnie.c",
                     ROOT / "src/embed.awk", *(ROOT / "src").glob("*.h")):
            shutil.copyfile(path, tree / path.relative_to(ROOT))
        (tree / "VERSION").write_text(uppercase_version() + "\n")
        for path in [OVERLAY / "exact.h", *OVERLAY.glob("fallback*.h")]:
            shutil.copyfile(path, src / path.name)
        keywords = json.loads((ROOT / "docs/keywords.json").read_text())
        (src / "keywords.inc").write_text("".join(json.dumps(k["keyword"]) + ",\n" for k in keywords))
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "fallback.patch"],
                       cwd=src, check=True)
        subprocess.run(["make", "-s", "build/bootstrap"], cwd=tree, check=True)
        compiler = recover(tree, roots) if roots else tree / "build/bootstrap"
        with output.open("xb") as dest:
            dest.write(compiler.read_bytes())
        output.chmod(0o755)


if __name__ == "__main__":
    from compatibility import historical
    historical(__file__, compiler=False)
