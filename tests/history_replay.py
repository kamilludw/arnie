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

    build.mkdir(exist_ok=True)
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
        source = tree / "build" / ("independent-" + unit + ".c")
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


def check_fresh(tree):
    # Only for the nonexecuting timestamp query: the order-only phony
    # seed check is always pending. The dry run and real test both retain it.
    query = subprocess.run(["make", "-q", "-o", "seed-integrity", "build/arnie", "build/mixed"],
                           cwd=tree)
    if query.returncode:
        raise ValueError("legacy launcher would be rebuilt")


def make_test(tree):
    launchers = [tree / "build" / name for name in ("arnie", "mixed")]
    original = [path.read_bytes() for path in launchers]
    check_fresh(tree)
    plan = subprocess.check_output(["make", "-n", "test"], cwd=tree, text=True).splitlines()
    if any("unittest" in cmd and "discover" in cmd for cmd in plan):
        raise ValueError("recursive test discovery")
    result = subprocess.run(["make", "test"], cwd=tree, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=360)
    if result.returncode:
        sys.stderr.write(result.stdout)
        result.check_returncode()
    if [path.read_bytes() for path in launchers] != original:
        raise ValueError("legacy launcher replaced")
    # Make echoes the expanded recipe lines in order. Preserve quotes,
    # repeated commands and the distinct compiler operands.
    lines = iter(result.stdout.splitlines())
    for cmd in plan:
        if cmd not in lines:
            raise ValueError(("missing recipe", cmd))
    return plan


def standalone(staged, tree):
    for app, folder, prefix in (("arnie", staged.parent / "ordinary", "legacy"),
                                ("mixed", staged / "build", "mixed")):
        objects = [folder / (prefix + "-" + name + ".o") for name in ("host", "scanner", "driver")]
        command(tree, "cc", "-std=c17", "tools/target/legacy_launch.c", *objects, "-o", "build/" + app)


def history(staged, discovery=False, assembled=False):
    import json
    import shutil
    from rehearsal import snapshot

    root = Path(__file__).resolve().parents[1]
    tree = staged.parent / "replay"
    tree.mkdir()
    for path in ("src", "examples", "tests", "tools"):
        shutil.copytree(root / path, tree / path, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(staged.parent / "reference/legacy", tree / "seed")
    for name in ("Makefile", "VERSION", "docs/keywords.json"):
        dest = tree / name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(root / name, dest)
    if discovery:
        shutil.copyfile(root / "README.md", tree / "README.md")
        shutil.copytree(root / "docs", tree / "docs", dirs_exist_ok=True)
    original = snapshot(tree)
    build = tree / "build"
    # Build the real legacy prerequisites, including stage C, the mixed
    # scanner translation and the embedded runtime used by isolated probes.
    command(tree, "make", "-s", "build/arnie", "build/mixed")
    legacy = staged / "legacy"
    command(legacy, "make", "-s", "build/scanner")
    for name in ("bootstrap", "scanner"):
        shutil.copy(legacy / "build" / name, build / name)
    launchers(staged, build)
    if discovery:
        standalone(staged, tree)
    independent(tree)
    # Move the entire launch environment before use. No original working
    # directory or neighboring compiler from the generating checkout is needed.
    tree = tree.rename(staged.parent / "historical")
    controls(tree, root / "tools/target/namemode.arn")
    if discovery:
        build = tree / "build"
        check_fresh(tree)
        launch = snapshot(build)
        flags = ["--original"] if assembled else []
        process = subprocess.run([sys.executable, "-B", "tests/discovery_replay.py", *flags], cwd=tree,
                                 stdout=subprocess.PIPE, timeout=650 if assembled else 320)
        process.check_returncode()
        after = snapshot(build)
        if any(after.get(path) != data for path, data in launch.items()):
            raise ValueError("launcher changed")
        report = json.loads((build / "discovery.json").read_bytes())
    else:
        commands = make_test(tree)
        reports = replay(tree)
        report = dict(grammar="legacy", default="uppercase", milestones=reports, make_test=commands,
                      single_grammar=["bootstrap", "independent", "scanner"])
    if {p: data for p, data in snapshot(tree).items() if p.parts[0] != "build"} != original:
        raise ValueError("replay modified its inputs")
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    history(Path.cwd(), sys.argv[1:2] == ["--discovery"],
            sys.argv[1:] == ["--discovery", "--assembled"])
