"""Build the opt-in target compiler from a temporary Arnie tree."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / "tools/target"


def overlay(work):
    syntax = work / "syntax"
    syntax.mkdir()
    for path in (ROOT / "src/syntax").glob("*.arn"):
        shutil.copyfile(path, syntax / path.name)
    for name in ("scanner.arn", "inputs.h", "inventory.h"):
        shutil.copyfile(ROOT / "src" / name, work / name)
    shutil.copyfile(OVERLAY / "names.arn", syntax / "names.arn")
    shutil.copyfile(OVERLAY / "exact.h", work / "exact.h")
    for patch in ("compiler.patch", "inventory.patch"):
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / patch],
                       cwd=work, check=True)


def prepare(work):
    overlay(work)
    # Build the current emission preamble without changing legacy host objects.
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        src = tree / "src"
        src.mkdir()
        for path in [ROOT / "src/embed.awk", *(ROOT / "src").glob("*.h")]:
            shutil.copyfile(path, src / path.name)
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "fallback_runtime.patch"],
                       cwd=src, check=True)
        subprocess.run(["make", "-s", "-f", ROOT / "Makefile", "build/ir.inc"], cwd=tree, check=True)
        shutil.copyfile(tree / "build/ir.inc", work / "ir.inc")
    with (work / "generated.c").open("wb") as code:
        subprocess.run([ROOT / "build/arnie", "emit-c", work / "scanner.arn"],
                       check=True, stdout=code)
    subprocess.run(["cc", "-std=c17", "-I", work, "-I", ROOT / "build",
                    OVERLAY / "main.c", "-o", work / "target"], check=True)


def stage(work, dest, choices):
    from naming import Project

    # Choices are tied to the overlaid source bytes, including changed spans.
    scanner = Project(work / "scanner.arn", ROOT / "build/arnie", choices=choices)
    shutil.copyfile(ROOT / "src/driver.arn", work / "driver.arn")
    subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", OVERLAY / "driver.patch"],
                   cwd=work, check=True)
    driver = Project(work / "driver.arn", ROOT / "build/arnie", driver=True)
    for project in (scanner, driver):
        plan = project.preview(None)
        if plan["issues"]:
            raise ValueError(f"unresolved migration issues: {plan['issues']}")
        for name, text in plan["files"].items():
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as source:
                source.write(text.encode())


def self_host(work, dest, choices):
    from target_c import uppercase_version

    stage(work, dest, choices)
    units = [("scanner", "check", "emit-c", ["-Dmain=arnie_tokens"]),
             ("driver", "check-driver", "driver-c",
              ["-include", ROOT / "src/native.h", "-Dmain=arnie_driver"])]
    objects = []
    for stem, check, emit, flags in units:
        source = dest / (stem + ".arn")
        c = source.with_suffix(".c")
        subprocess.run([work / "target", check, source], check=True)
        with c.open("xb") as code:
            subprocess.run([work / "target", emit, source], check=True, stdout=code)
        objects.append(work / (stem + ".o"))
        subprocess.run(["cc", "-std=c17", *flags, "-c", c, "-o", objects[-1]], check=True)

    # cache_io.h reads ../build/version.inc for both the shared cache key
    # and manifest toolchain. The dual builder reuses this staged host.
    metadata = work.parent / "build"
    metadata.mkdir()
    shutil.copyfile(work / "ir.inc", metadata / "ir.inc")
    (metadata / "version.inc").write_text("#define ARNIE_VERSION " + json.dumps(uppercase_version()) + "\n")
    shutil.copyfile(ROOT / "src/cache_io.h", work / "cache_io.h")
    # Use the same exact-case inventory headers for the linked compiler.
    shutil.copyfile(ROOT / "src/independent.c", work / "independent.c")
    linked = dest / "arnie"
    subprocess.run(["cc", "-std=c17", "-DARNIE_UPPERCASE", "-iquote", ROOT / "src", work / "independent.c",
                    *objects, "-o", linked], check=True)
    for stem, check, emit, _ in units:
        source = dest / (stem + ".arn")
        subprocess.run([linked, check, source], check=True)
        regenerated = subprocess.check_output([linked, emit, source])
        if regenerated != source.with_suffix(".c").read_bytes():
            raise ValueError(f"{stem} translation did not reproduce")


def build(output, choices=None):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "src"
        work.mkdir()
        prepare(work)
        if choices is not None:
            dest = work / "staged"
            self_host(work, dest, choices)
            shutil.copytree(dest, output)
        else:
            with output.open("xb") as dest:
                dest.write((work / "target").read_bytes())
            output.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", required=True, type=Path, help="new executable or self-host directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--snapshot", action="store_true", help="export only reviewed uppercase sources")
    mode.add_argument("--self-host", action="store_true", help="stage and reproduce both uppercase roots")
    parser.add_argument("--choices", type=Path, help="explicit scanner choices for the target overlay")
    args = parser.parse_args()
    if (args.self_host or args.snapshot) != bool(args.choices):
        parser.error("pair --choices with --self-host or --snapshot")
    try:
        if args.snapshot:
            from target_snapshot import export
            export(args.o, args.choices, overlay, stage)
        else:
            build(args.o, args.choices)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")
