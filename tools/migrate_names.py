"""Preview a checked source graph, optionally export to a fresh directory."""
import argparse
import difflib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def spelling(name):
    if name.isupper():
        return name
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).upper()


def migrate(args, stage):
    entry = args.source.resolve()
    root = entry if entry.is_dir() else entry.parent
    if (root / "arnie.mod").exists():
        print(f"{root}/arnie.mod: review manifest and assets manually before migrating", file=sys.stderr)
        return 1
    # Only consume the trace after the complete semantic check succeeds.
    result = subprocess.run([args.compiler, "--name-sites", "check", entry], stdout=subprocess.PIPE)
    if result.returncode:
        return result.returncode
    files = {}
    names = {}
    active = {}
    conflicts = {}

    def declare(kind, owner, path, line, column, old):
        new = spelling(old)
        key = owner, new
        site = f"{path}:{line}:{column}"
        if kind == "pop":
            active[key].pop()
            return
        if kind == "push":
            # A local may collide with any still-live binding or module declaration.
            visible = active.setdefault(key, [])
            prior = names.get(("global", owner, new), {})
            if visible or prior:
                group = conflicts.setdefault(key, {})
                for original, location in visible + [(old, site)]:
                    group.setdefault(original, set()).add(location)
                for original, sites in prior.items():
                    group.setdefault(original, set()).update(sites)
            visible.append((old, site))
        else:
            names.setdefault((kind, owner, new), {}).setdefault(old, set()).add(site)

    for row in result.stdout.splitlines():
        site = json.loads(row)
        if isinstance(site, str):
            files.setdefault(Path(site), {})
            continue
        if len(site) == 6:
            declare(*site)
            continue
        path, offset, line, column, old = site
        new = spelling(old)
        files.setdefault(Path(path), {})[offset] = (old, new)
        if len(new) > 63 or new in {"AFFIRMATIVE", "NEGATIVE", "REPEAT"}:
            names.setdefault(("invalid", 0, new), {}).setdefault(old, set()).add(f"{path}:{line}:{column}")

    failed = False
    for key, origins in list(names.items()) + list(conflicts.items()):
        name = key[-1]
        if len(origins) > 1 or len(name) > 63 or name in {"AFFIRMATIVE", "NEGATIVE", "REPEAT"}:
            failed = True
            print(f"unsafe rename to {name}", file=sys.stderr)
            for old, sites in origins.items():
                for location in sorted(sites):
                    print(f"  {location} {old}", file=sys.stderr)
    if failed:
        return 1

    preview = []
    for path, edits in sorted(files.items()):
        rel = path.relative_to(root)
        target = Path(*(spelling(p) for p in rel.parts[:-1]), rel.name)
        original = path.read_bytes()
        updated = bytearray(original)
        for start, (old, new) in sorted(edits.items(), reverse=True):
            if original[start:start+len(old)] != old.encode():
                raise ValueError(f"source changed during check at {path}:{start}")
            updated[start:start+len(old)] = new.encode()
        output = stage / target
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as stream:
            stream.write(updated)
        if rel != target:
            preview.append(f"rename {rel} -> {target}\n")
        preview.extend(difflib.unified_diff(original.decode().splitlines(True),
                                            updated.decode().splitlines(True), str(rel), str(target)))
    check = subprocess.run([args.compiler, "--strict-names", "check",
                            stage if entry.is_dir() else stage / entry.name])
    if check.returncode:
        return check.returncode
    if args.output:
        shutil.copytree(stage, args.output)
    sys.stdout.writelines(preview)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--compiler", default="build/arnie")
    parser.add_argument("--output", type=Path, help="new directory for the checked source graph")
    if sys.argv[0] == "-c":
        # The native driver passes its own executable and validated positional operands.
        args = argparse.Namespace(compiler=sys.argv[1], source=Path(sys.argv[2]),
                                  output=Path(sys.argv[3]) if len(sys.argv) == 4 else None)
    else:
        args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as temp:
            return migrate(args, Path(temp))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
