"""Stage a complete guide in temporary storage after explicit collision review."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

import dual
import guide_projects
import naming

ROOT = dual.ROOT
GUIDE = ROOT / "docs/guide.md"
FENCES = re.compile(rb"^```text\n(.*?)^```", re.M | re.S)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reviews(manifest, sources):
    decisions = {}
    if manifest is None:
        return decisions
    entries = json.loads(manifest.read_bytes())
    if not isinstance(entries, list) or not all(isinstance(name, str) for name in entries):
        raise ValueError("expected a list of review paths")
    for name in entries:
        path = manifest.parent / name
        rows = json.loads(path.read_bytes())
        if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"invalid review: {path}")
        key = rows[0].get("sha256")
        source = rows[0].get("path")
        if (not isinstance(source, str) or Path(source).name != source or not source.endswith(".arn")
                or not isinstance(key, str) or sources.count(key) != 1 or key in decisions
                or digest((ROOT / "examples" / source).read_bytes()) != key):
            raise ValueError(f"stale or duplicate guide review: {path}")
        decisions[key] = (source, path, rows)
    return decisions


def execute(app, directory, *args):
    result = subprocess.run([app, *args], cwd=directory, input=b"", capture_output=True, timeout=60)
    if result.returncode or result.stderr:
        raise ValueError((args, result.returncode, result.stderr[:300]))
    return result.stdout


def run(work, manifest, *, checkout=None):
    original = GUIDE.read_bytes()
    fences = list(FENCES.finditer(original))
    sources = [digest(match[1]) for match in fences]
    decisions = reviews(manifest, sources)
    pending, blocked = [], []
    legacy, upper = work / "original", work / "staged"
    for number, (match, key) in enumerate(zip(fences, sources), 1):
        name, path, rows = decisions.get(key, ("guide.arn", None, []))
        relative = Path(str(number), name)
        src = legacy / relative
        src.parent.mkdir(parents=True)
        src.write_bytes(match[1])
        dest = (upper / relative).parent
        raw = naming.Project(src, ROOT / "build/arnie").preview(dest)
        if raw["issues"]:
            if raw["files"] or raw["moves"]:
                raise ValueError("ambiguous edits")
            if not rows:
                blocked.append(dict(raw["issues"][0], program=number, sha256=key,
                                    additional=raw["issues"][1:]))
                continue
        if rows:
            sites = [site for issue in raw["issues"] for site in issue["sites"]]
            if (len(rows) != len(raw["issues"]) or
                    any(issue["code"] != "collision" or len(issue["sites"]) != 2 for issue in raw["issues"])
                    or any(site["path"] != name or match[1][site["start"]:site["end"]] != site["name"].encode()
                           for site in sites)
                    or any(row.get("sha256") != key or not any(site.items() <= row.items() for site in sites)
                           for row in rows)):
                raise ValueError(f"stale guide choices: {path}")
            raw = naming.Project(src, ROOT / "build/arnie", choices=path).preview(dest)
        if raw["issues"] or raw["moves"] or set(raw["files"]) != {name}:
            raise ValueError(("unresolved guide migration", number))
        pending.append((relative, path, raw["files"][name].encode()))
    if blocked:
        print(json.dumps(dict(blocked=blocked, staged=0)))
        return 1

    # Preserve all bytes outside the runnable fences, including prose and shell examples.
    replacements = iter(data for _, _, data in pending)
    staged = FENCES.sub(lambda m: original[m.start():m.start(1)] + next(replacements)
                        + original[m.end(1):m.end()], original)
    upper.mkdir()
    (upper / "guide.md").write_bytes(staged)
    programs = FENCES.findall((upper / "guide.md").read_bytes())
    if programs != [data for _, _, data in pending] or not programs:
        raise ValueError("changed guide inventory")
    if checkout is None:
        app = work / "arnie"
        dual.build(app, ROOT / "tools/target/scanner-names.json", rehearsal=True)
    else:
        app = checkout / "build/arnie"
    for base in (legacy, upper):
        (base / "examples").mkdir()
        (base / "examples/hello.arn").write_bytes((ROOT / "examples/hello.arn").read_bytes())
    staged, modules = guide_projects.rehearse(staged, legacy / "examples", upper / "examples", app, execute,
                                              checkout / "examples" if checkout else None)
    (upper / "guide.md").write_bytes(staged)
    if checkout:
        guide = checkout / "docs/guide.md"
        guide.write_bytes(staged)
        if FENCES.findall(guide.read_bytes()) != programs:
            raise ValueError("assembled guide differs")
    outputs = []
    for key, (relative, path, data) in zip(sources, pending):
        src, dst = legacy / relative, upper / relative
        dst.parent.mkdir()
        dst.write_bytes(data)
        again = naming.Project(src, ROOT / "build/arnie", choices=path).preview(dst.parent)
        if again != dict(files={}, issues=[], moves=[]):
            raise ValueError(("nonempty repeat preview", relative, again))
        for base, mode, expected in ((legacy, ("--names=legacy",), src.read_bytes()), (upper, (), data)):
            execute(app, base, *mode, "fmt", relative, "--check")
            if execute(app, base, *mode, "fmt", relative, "--stdout") != expected:
                raise ValueError(("noncanonical guide program", relative))
        output = execute(app, legacy, "--names=legacy", "run", relative)
        if execute(app, upper, "run", relative) != output:
            raise ValueError(("changed output", relative))
        if digest(src.read_bytes()) != key or dst.read_bytes() != data:
            raise ValueError(("program changed", relative))
        outputs.append(digest(output))
    if GUIDE.read_bytes() != original:
        raise ValueError("guide changed")
    report = dict(modules=modules, staged=len(programs), legacy_runs=len(outputs), uppercase_runs=len(outputs),
                          repeat_previews=len(outputs), reviews=len(decisions), sources=sources, outputs=outputs,
                          choices=sum(len(rows) for _, _, rows in decisions.values()),
                          changed=sum(digest(data) != key for data, key in zip(programs, sources)))
    if checkout:
        return report
    print(json.dumps(report))
    return 0
