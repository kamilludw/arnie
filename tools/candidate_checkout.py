"""Rehearse the root verify target with a complete, explicit legacy checkout."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import offline
import target
import target_snapshot as snapshot

ROOT = target.ROOT
sys.path.insert(0, str(ROOT / "tests"))
import assembly
import history_replay
import rehearsal

DISCOVER = "python3 -B tools/parallel.py python3 -B -m unittest discover -s tests -p 'test_*.py'"
ENV = dict(PATH="/usr/bin:/bin", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")


def run(tree, *args, timeout=240):
    return subprocess.check_output(args, cwd=tree, env=ENV, timeout=timeout)


def edit(path, *pairs):
    data = path.read_text()
    for before, after in pairs:
        if data.count(before) != 1:
            raise ValueError(("review staged input", path, before[:100]))
        data = data.replace(before, after)
    path.write_text(data)


def stage(tree, upper):
    offline.prepare(tree, upper)
    (tree.parent / "arnie.c").rename(tree / "src/arnie.c")
    (tree.parent / "legacy.c").rename(tree / "legacy/src/arnie.c")
    (tree / "seed/manifest.json").write_bytes(run(tree, "python3", "tools/reviewed_seed.py"))
    # Release identity stays numeric. The build identity still separates grammars.
    shutil.copyfile(ROOT / "VERSION", tree / "VERSION")
    edit(tree / "tools/reviewed_seed.py",
         ('version = Path("VERSION").read_bytes()',
          'version = Path("VERSION").read_bytes().removesuffix(b"\\n") + b"+names.uppercase\\n"'))
    (tree / "legacy").rename(tree / "tools/legacy")
    (tree / "offline.mk").rename(tree / "tools/offline.mk")
    with (tree / "tools/offline.mk").open("ab") as stream:
        stream.write((ROOT / "tools/target/candidate.mk").read_bytes())
    make = tree / "Makefile"
    # The exact original target, including its prerequisites, runs in the
    # compatibility tree. The staged root additionally tests its own build.
    text = make.read_text()
    recipe = text[text.index("test: build/arnie"):text.index("\nclean:")]
    edit(make, ("include offline.mk", "include tools/offline.mk"),
         ("python3 tools/bench.py $(if", "python3 tools/bench.py --names uppercase $(if"),
         ('"$$(cat VERSION)"', '"$$(cat VERSION)+names.uppercase"'),
         (recipe, recipe.splitlines()[0] + """
	sh tests/milestones/0.24.0.sh "$(CURDIR)/build/arnie"
	python3 -B showcase/verify_report.py
	build/arnie check showcase/demo.arn
	python3 -B tests/discovery_replay.py --assembled
	$(MAKE) -C compatibility test
"""), ("\t" + DISCOVER, "\tcd compatibility && " + DISCOVER))


def inventory(tree):
    script = """import json, sys, unittest
sys.path.insert(0, 'tests')
from discovery_replay import cases, classify
from pathlib import Path
groups = json.loads(Path('tests/discovery_groups.json').read_bytes())
modules = classify([p.stem for p in Path('tests').glob('test_*.py')], groups)
loader = unittest.TestLoader()
ids = sorted(t.id() for t in cases(loader.discover('tests')))
if loader.errors or len(set(ids)) != len(ids) or set(modules) != {i.split('.')[0] for i in ids}:
    raise ValueError(('incomplete discovery', loader.errors))
print(json.dumps(ids))"""
    return json.loads(run(tree, "python3", "-B", "-c", script))


def populate(tree):
    compat = tree / "compatibility"
    index = ROOT / ".compatibility-inputs"
    names = index.read_text() if index.exists() else run(ROOT, "git", "ls-files", "-z").decode()
    files = names.split("\0")[:-1]
    for name in files:
        source = ROOT / name
        destination = compat / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, destination)
        if name.startswith(("examples/", "seed/")) or (name.startswith("src/") and name.endswith(".arn")):
            continue
        staged = tree / name
        if not staged.exists():
            staged.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, staged)
        if name.startswith(("tests/", ".github/", "showcase/")) or name in ("tools/release.py", "VERSION"):
            if source.read_bytes() != staged.read_bytes():
                raise ValueError(("modified candidate input", name))
    ids = inventory(ROOT)
    if inventory(compat) != ids or inventory(tree) != ids:
        raise ValueError("candidate discovery inventory differs")
    print("Candidate inventory checked,", len(ids), "tests per tree", file=sys.stderr)
    return ids


def legacy(tree):
    compat = tree / "compatibility"
    run(compat, "make", "-s", "build/arnie", "build/mixed", "build/scanner")
    for name, prefix in (("arnie", "legacy"), ("mixed", "mixed")):
        shutil.copy(tree / "build" / name, compat / "build" / (name + "-dual"))
        objects = [tree / "build" / (prefix + "-" + unit + ".o") for unit in ("host", "scanner", "driver")]
        run(compat, "cc", "-std=c17", "tools/target/legacy_launch.c", *objects, "-o", "build/" + name)
    history_replay.independent(compat)
    history_replay.check_fresh(compat)
    history_replay.controls(compat, tree / "examples/namemode.arn")
    return run(compat, "make", "-n", "test").decode().splitlines()


def execute(tree, manifest, verify):
    run(tree, "make", "-s")
    report = assembly.run(tree, manifest)
    ids = populate(tree)
    run(tree, "python3", "tools/release.py")
    run(tree, "make", "-s", "build/mixed", "build/independent")
    run(tree, "sh", "tests/milestones/0.24.0.sh", tree / "build/arnie")
    for root in ("driver", "scanner"):
        run(tree, "cmp", f"seed/{root}.c", f"build/stage/{root}.c")
    run(tree, "python3", "-B", "-c", """import sys, unittest
sys.path.insert(0, 'tests')
from uppercase_cache import check_pair
check_pair(unittest.TestCase(), ['build/arnie', '--names=legacy'], ['build/arnie'],
           peer=['build/arnie', '--names=uppercase'])""")
    run(tree, "python3", "-B", "showcase/verify_report.py")
    run(tree, "build/arnie", "check", "showcase/demo.arn")
    plan = legacy(tree)
    result = dict(inventory=ids, version=(tree / "VERSION").read_text().strip(),
                  showcase={str(k): v.hex() for k, v in rehearsal.snapshot(tree / "showcase").items()},
                  assembly=report, grammar="uppercase", compatibility="legacy", seed_checks=2,
                  cache_isolated=True, regression=True)
    if verify:
        result.update(verify_root(tree, ids, plan))
    print(json.dumps(result, sort_keys=True))


def candidate(work, choices, manifest, verify):
    review = snapshot.review()
    snapshot.checked(choices, review["choices"])
    snapshot.inventory(ROOT, review["export"])
    tree = work / "candidate"
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "src"
        upper = source / "uppercase"
        upper.mkdir(parents=True)
        target.prepare(source)
        target.self_host(source, upper, choices)
        stage(tree, upper)
    execute(tree, manifest, verify)


def verify_root(tree, ids, plan):
    command = ["make", "verify"]
    compat = tree / "compatibility"
    launchers = {app: (compat / "build" / app).read_bytes() for app in ("arnie", "mixed")}

    def immutable():
        return {name: rehearsal.snapshot(tree / name) for name in
                ("src", "seed", "tools", "examples", "docs", "tests", "showcase", ".github",
                 "compatibility/src", "compatibility/tests", "compatibility/seed", "compatibility/tools")}

    before = immutable()
    history_replay.check_fresh(compat)
    print("Running make verify in the uppercase candidate root", file=sys.stderr)
    log = tree.parent / "verify.log"
    with log.open("wb") as stream:
        process = subprocess.run(command, cwd=tree, env=ENV, stdout=stream,
                                 stderr=subprocess.STDOUT, timeout=4900)
    text = log.read_text(errors="replace")
    if process.returncode:
        print(text[-6000:], file=sys.stderr)
        process.check_returncode()
    outer_command = "cd compatibility && " + DISCOVER
    if text.splitlines().count(outer_command) != 1:
        raise ValueError("missing or repeated discovery command")
    lines = iter(text.splitlines())
    for expected in ["python3 tests/seed.py", 'sh tests/milestones/0.24.0.sh "' + str(tree) + '/build/arnie"',
                     "python3 -B showcase/verify_report.py", "build/arnie check showcase/demo.arn",
                     "python3 -B tests/discovery_replay.py --assembled", *plan,
                     outer_command,
                     "python3 tools/release.py"]:
        if expected not in lines:
            raise ValueError(("missing verify command", expected))
    # Historical targets can emit their own unittest summaries. Require
    # one successful summary in each of the two discovery command windows.
    staged = text.split("python3 -B tests/discovery_replay.py --assembled\n", 1)[1]
    sections = re.split(r"^.*make -C compatibility test$", staged, maxsplit=1, flags=re.M)
    if len(sections) != 2:
        raise ValueError("missing compatibility submake")
    outer = sections[1].split(outer_command + "\n", 1)[1]
    counts = [re.findall(r"^Ran (\d+) tests in [^\n]+\n\nOK$", part, re.M)
              for part in (sections[0], outer.split("python3 tools/release.py\n", 1)[0])]
    discovery = json.loads((tree / "build/discovery.json").read_bytes())
    assembled = len(discovery["passed"])
    if counts != [[str(assembled)], [str(len(ids))]]:
        raise ValueError(("incomplete discovery", counts, assembled, len(ids)))
    if immutable() != before:
        raise ValueError("candidate inputs changed")
    for app, data in launchers.items():
        if (compat / "build" / app).read_bytes() != data:
            raise ValueError(("compatibility launcher changed", app))
    history_replay.controls(compat, tree / "examples/namemode.arn")
    return dict(root_command=command, outer=len(ids), assembled=assembled, fallback=True,
                legacy_commands=len(plan))
