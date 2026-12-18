"""Replay every original milestone with its published compiler operand."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys


def replay(tree):
    # Preserve the special compiler operands from the ordinary test target.
    commands = re.findall(r'^\tsh (tests/milestones/\S+\.sh) "\$\(CURDIR\)/(build/\w+)"$',
                          (tree / "Makefile").read_text(), re.M)
    operands = dict(commands)
    scripts = sorted((tree / "tests/milestones").glob("*.sh"),
                     key=lambda path: tuple(map(int, path.stem.split("."))))
    seen = {}
    for script in scripts:
        name = script.relative_to(tree).as_posix()
        compiler = operands.get(name, "build/arnie")
        data = script.read_bytes()
        result = subprocess.run(["sh", name, tree / compiler], cwd=tree, timeout=120,
                                stdout=sys.stderr, stderr=sys.stderr)
        if result.returncode:
            raise ValueError((name, compiler, result.returncode))
        if script.read_bytes() != data:
            raise ValueError(("script changed", name))
        seen[name] = {"compiler": compiler, "sha256": hashlib.sha256(data).hexdigest()}
    if not seen or operands.keys() - seen.keys():
        raise ValueError("incomplete milestone inventory")
    return seen


def launchers(staged, build):
    """Select legacy for an entire process. Forward every original operand."""
    import shutil

    build.mkdir()
    originals = {"arnie": staged.parent / "ordinary/arnie", "mixed": staged / "build/mixed"}
    for name, source in originals.items():
        shutil.copy(source, build / (name + "-dual"))
        launcher = build / name
        launcher.write_text('#!/bin/sh\nexec "${0%/*}/' + name + '-dual" --names=legacy "$@"\n')
        launcher.chmod(0o755)


def command(tree, *args, status=0, error=b""):
    result = subprocess.run(args, cwd=tree, capture_output=True, timeout=120)
    if (result.returncode != status or (error and error not in result.stderr)
            or (not error and result.stderr) or (status and result.stdout)):
        raise ValueError((args, result.returncode, result.stderr[-600:]))
    return result.stdout


def independent(tree):
    # Use the real exported legacy host and freshly generated C translations.
    compiler = "build/arnie"
    (tree / "build/host.c").write_bytes(command(tree, compiler, "independent-host"))
    objects = []
    for unit, mode, entry, flags in (("scanner", "scanner-ir", "arnie_tokens", []),
                                     ("driver", "driver-project-ir", "arnie_driver",
                                      ["-include", "src/native.h"])):
        data = command(tree, compiler, mode, "src/" + unit + ".arn")
        if data != (tree / "seed" / (unit + ".c")).read_bytes():
            raise ValueError(("legacy translation changed", unit))
        source = tree / "build" / (unit + ".c")
        source.write_bytes(data)
        obj = source.with_suffix(".o")
        command(tree, "cc", "-std=c17", *flags, "-Dmain=" + entry, "-c", source, "-o", obj)
        objects.append(obj)
    command(tree, "cc", "-std=c17", "build/host.c", *objects, "-o", "build/independent")


def controls(tree, upper):
    import json

    original = "examples/namemode.arn"
    for name in ("arnie", "mixed"):
        raw, selected = "build/" + name + "-dual", "build/" + name
        command(tree, raw, "check", original, status=1, error=b"E004")
        if command(tree, raw, "run", upper) != b"items 42\n":
            raise ValueError(("wrong default", name))
        command(tree, selected, "--names=uppercase", "check", upper, status=2, error=b"usage:")
    for name in ("arnie", "mixed", "bootstrap", "independent"):
        app = "build/" + name
        if command(tree, app, "run", original) != b"items 42\n":
            raise ValueError(("legacy output", name))
        command(tree, app, "check", upper, status=1, error=b"E004")
        if name != "bootstrap":
            if json.loads(command(tree, app, "conformance")) != {"cases": 11, "divergences": []}:
                raise ValueError(("legacy corpus", name))
    command(tree, "build/scanner", "check-arnie", ".", original)
    command(tree, "build/scanner", "check-arnie", ".", upper, status=1, error=b"E004")
    command(tree, sys.executable, "-I", "-B", "tests/scanner.py", "build/arnie", "build/scanner")


def history(staged):
    import json
    import shutil
    from rehearsal import snapshot

    root = Path(__file__).resolve().parents[1]
    tree = staged.parent / "replay"
    tree.mkdir()
    for path in ("src", "examples", "tests/milestones"):
        shutil.copytree(root / path, tree / path)
    shutil.copytree(staged.parent / "reference/legacy", tree / "seed")
    for name in ("Makefile", "VERSION", "tests/scanner.py", "tests/emitter_compat.py", "docs/keywords.json"):
        dest = tree / name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(root / name, dest)
    original = snapshot(tree)
    build = tree / "build"
    launchers(staged, build)
    legacy = staged / "legacy"
    command(legacy, "make", "-s", "build/scanner")
    for name in ("bootstrap", "scanner"):
        shutil.copy(legacy / "build" / name, build / name)
    independent(tree)
    # Move the entire launch environment before use. No original working
    # directory or neighboring compiler from the generating checkout is needed.
    tree = tree.rename(staged.parent / "historical")
    controls(tree, root / "tools/target/namemode.arn")
    reports = replay(tree)
    if {p: data for p, data in snapshot(tree).items() if p.parts[0] != "build"} != original:
        raise ValueError("replay modified its inputs")
    print(json.dumps(dict(grammar="legacy", default="uppercase", milestones=reports,
                          single_grammar=["bootstrap", "independent", "scanner"]), sort_keys=True))


if __name__ == "__main__":
    history(Path.cwd())
