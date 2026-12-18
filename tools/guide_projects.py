"""Rehearse the guide's four entries and one shared library fence."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

import naming

FENCES = re.compile(rb"^```arnie\n(.*?)^```", re.M | re.S)
ENTRIES = ("cached.arn", "manifest.arn", "parallel.arn", "modules.arn")
DOCUMENTED = (*ENTRIES, "maths/double.arn")
FILES = (*DOCUMENTED, "maths/add.arn")
ROOT = naming.ROOT


def destination(name):
    path = Path(name)
    return Path(str(path.parent).upper()) / path.name


def reject_case(app, root):
    codes = []
    for name in ENTRIES:
        result = subprocess.run([app, "check", name, "--json"], cwd=root,
                                capture_output=True, timeout=30)
        if result.returncode != 1 or result.stdout:
            raise ValueError(("wrong-case directory accepted", name))
        error = json.loads(result.stderr)
        start, end = error["start"], error["end"]
        if error["code"] != "E007" or (root / name).read_bytes()[start:end] != b"MATHS":
            raise ValueError(("incorrect directory diagnostic", name, error))
        codes.append(error["code"])
    return codes


def rehearse(guide, legacy, upper, app, execute, assembled=None):
    bodies = FENCES.findall(guide)
    if len(bodies) != len(DOCUMENTED):
        raise ValueError("unreviewed guide module inventory")
    originals = dict(zip(DOCUMENTED, bodies))
    for name in FILES:
        if not naming.exact(ROOT / "examples", Path(name)):
            raise ValueError(("missing guide project input", name))
        data = (ROOT / "examples" / name).read_bytes()
        if originals.setdefault(name, data) != data:
            raise ValueError(("guide and example differ", name))
        path = legacy / name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as stream:
            stream.write(originals[name])

    # Plan independently so conflicting edits to shared files cannot disappear.
    planned = {}
    compiler = ROOT / "build/arnie"
    move = {"from": "maths", "via": ".arnie-move-maths", "to": "MATHS"}
    for name in ENTRIES:
        plan = naming.Project(legacy / name, compiler).preview(upper)
        if plan["issues"] or plan["moves"] != [move]:
            raise ValueError(("unresolved module move", name, plan["issues"]))
        if set(plan["files"]) != {name, "MATHS/add.arn", "MATHS/double.arn"}:
            raise ValueError(("incomplete project", name))
        for rel, text in plan["files"].items():
            if planned.setdefault(rel, text) != text:
                raise ValueError(("conflicting guide project edits", rel))

    replacements = iter(planned[str(destination(name))].encode() for name in DOCUMENTED)
    staged = FENCES.sub(lambda m: guide[m.start():m.start(1)] + next(replacements)
                        + guide[m.end(1):m.end()], guide)
    migrated = dict(zip(DOCUMENTED, FENCES.findall(staged)))
    (upper / move["from"]).mkdir()
    for name in FILES:
        data = planned[str(destination(name))].encode()
        if migrated.setdefault(name, data) != data:
            raise ValueError(("bad staged guide fence", name))
        with (upper / name).open("xb") as stream:
            stream.write(migrated[name])
    wrong_case = reject_case(app, upper)
    (upper / move["from"]).rename(upper / move["via"])
    (upper / move["via"]).rename(upper / move["to"])

    if assembled is not None:
        for name in FILES:
            path = destination(name)
            if not naming.exact(assembled, path) or (assembled / path).read_bytes() != migrated[name]:
                raise ValueError(("assembled module differs from guide", path))
        upper = assembled

    canonical = 0
    for name in FILES:
        for base, path, mode, data in ((legacy, Path(name), ("--names=legacy",), originals[name]),
                                       (upper, destination(name), (), migrated[name])):
            if not naming.exact(base, path):
                raise ValueError(("incorrect staged spelling", path))
            execute(app, base, *mode, "fmt", path, "--check")
            if execute(app, base, *mode, "fmt", path, "--stdout") != data:
                raise ValueError(("noncanonical project", path))
            canonical += 1

    outputs = {}
    for name in ENTRIES:
        again = naming.Project(legacy / name, compiler).preview(upper)
        if again != dict(files={}, issues=[], moves=[]):
            raise ValueError(("nonempty project preview", name, again))
        expected = (ROOT / "tests/output" / Path(name).with_suffix(".txt")).read_bytes()
        for base, mode in ((legacy, ("--names=legacy",)), (upper, ())):
            if execute(app, base, *mode, "run", name) != expected:
                raise ValueError(("guide project output changed", name))
        outputs[name] = hashlib.sha256(expected).hexdigest()
    for name in FILES:
        if ((legacy / name).read_bytes() != originals[name] or
                (upper / destination(name)).read_bytes() != migrated[name]):
            raise ValueError(("guide project modified", name))
    return staged, dict(sources={n: hashlib.sha256(originals[n]).hexdigest() for n in DOCUMENTED},
                        outputs=outputs, paths=sorted(planned), moves=[move], wrong_case=wrong_case,
                        canonical=canonical, repeat_previews=len(outputs))
