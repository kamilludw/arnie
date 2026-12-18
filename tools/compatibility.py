"""Materialize the historical source inputs without copying build products."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "build/compatibility"


def inputs():
    for path in ("AGENTS.md", "README.md", ".gitignore"):
        yield Path(path), ROOT / path
    for path in ("Makefile", "VERSION"):
        yield Path(path), ROOT / "tools/legacy" / path
    for name, folder in (("src", "tools/legacy/src"), ("seed", "seed/legacy"),
                         ("examples", "tools/fixtures/examples"), ("tests", "tests"),
                         ("milestones", "milestones"), ("showcase", "showcase"),
                         (".github", ".github"), ("docs", "docs"), ("tools", "tools")):
        for source in (ROOT / folder).rglob("*"):
            rel = Path(name) / source.relative_to(ROOT / folder)
            if not source.is_file() or "__pycache__" in rel.parts or ".DS_Store" in rel.parts:
                continue
            if rel.parts[:2] in (("tools", "legacy"), ("tools", "fixtures")):
                continue
            override = ROOT / "tools/fixtures" / rel
            yield rel, override if override.is_file() else source


def project():
    files = dict(inputs())
    for rel, source in files.items():
        target = DEST / rel
        if not target.exists() or source.read_bytes() != target.read_bytes() or source.stat().st_mode != target.stat().st_mode:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, target)
    (DEST / ".compatibility-inputs").write_text("\0".join(sorted(map(str, files))) + "\0")
    for directory in ("src", "seed", "tools", "tests", "milestones", "docs", "examples", ".github", "showcase"):
        for path in (DEST / directory).rglob("*"):
            if path.is_file() and path.relative_to(DEST) not in files:
                path.unlink()


if __name__ == "__main__":
    project()


def historical(script, *, compiler=True):
    """Run the original migration CLI with original inputs and the caller's cwd."""
    import os
    import subprocess
    import sys

    if compiler:
        result = subprocess.run(["make", "-s", "compatibility"], cwd=ROOT, stdout=subprocess.PIPE)
        if result.returncode:
            sys.stderr.buffer.write(result.stdout)
            raise SystemExit(result.returncode)
    else:
        project()
    command = DEST / "tools" / Path(script).name
    os.execv(sys.executable, [sys.executable, "-B", str(command), *sys.argv[1:]])
