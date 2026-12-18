"""Check the proposed default before dismantling the clean offline build."""
import json
import re
import shutil
import subprocess
import sys

import assembled_spec
import guide_rehearsal
import rehearsal
import reviewed_seed
import target_snapshot as snapshot

ROOT = snapshot.ROOT
PATTERN = r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*"
RULES = {
    "name": 'upper, { upper | digit | "_", (upper | digit) }',
    "moduleName": "name",
    "recordName": "name",
}


def validate(grammar):
    for symbol, rule in RULES.items():
        if re.findall(rf"^{symbol} += (.*) ;$", grammar, re.M) != [rule]:
            raise ValueError(f"stale naming rule for {symbol}")


def specification(tree):
    docs = tree / "docs"
    docs.mkdir()
    text = (ROOT / "docs/grammar.ebnf").read_text()
    begin = text.index("(* Migration preview")
    end = text.index("*)", begin) + 2
    text = (text[:begin] + """(* Uppercase default. Limit user names to 63 bytes. Exclude reserved
   tokens and standalone discard. Match imported directory spelling exactly.
   Preserve implicit self, external hosts, builtins and primitive types. *)
upper       = ? ASCII A through Z ? ;
digit       = ? ASCII 0 through 9 ? ;""" + text[end:])
    text = text.replace("PascalCase rule", "name rule").replace("are PascalCase", "use name")
    for symbol, rule in RULES.items():
        text = re.sub(rf"^({symbol} += )\?.*?\? ;$", rf"\g<1>{rule} ;", text, flags=re.M)
    grammar = docs / "grammar.ebnf"
    grammar.write_text(text)
    validate(grammar.read_text())
    spec = assembled_spec.stage(ROOT / "docs/spec.md", docs / "spec.md")
    if spec["identifier"] != PATTERN or spec["limit"] != 63:
        raise ValueError("staged grammar and specification disagree")
    return grammar.read_text(), spec


def probes(tree, app):
    grammar, spec = specification(tree)
    pattern = re.compile(spec["identifier"])
    rejected = 0
    for symbol in RULES:
        damaged = re.sub(rf"^{symbol} += .* ;$", f"{symbol} = legacy ;", grammar, flags=re.M)
        try:
            validate(damaged)
        except ValueError:
            rejected += 1
        else:
            raise ValueError("grammar mutation accepted")
    valid = ["X", "HTTP_2", "REPEAT_COUNT", "A" * 63]
    invalid = ["_NAME", "NAME_", "SOME__NAME", "2FAST", "userId", "UserId", "A" * 64]
    path = tree / "build/spelling.arn"
    for name in valid + invalid:
        data = f"IT'S SHOWTIME\n    STAY HERE {name} = 42\n    TALK TO THE HAND {name}\n"
        path.write_text(data)
        if len(name) <= spec["limit"] and pattern.fullmatch(name):
            rehearsal.run(app, tree, "run", path, expected=b"42\n")
        else:
            result = rehearsal.run(app, tree, "check", path, "--json", code=1, error=None)
            error = json.loads(result)
            start = data.index(name)
            if (error["code"], error["start"], error["end"]) != ("E004", start, start + len(name)):
                raise ValueError((name, error))
    return dict(valid=valid, invalid=invalid, rejected_mutations=rejected), spec


def run(tree, manifest):
    app = tree / "build/arnie"
    work = tree / "build/assembly"
    work.mkdir()
    grammar, spec = probes(tree, app)
    examples = rehearsal.rehearse(app, work, checkout=tree)
    guide = guide_rehearsal.run(work / "guide", manifest, checkout=tree)
    if not isinstance(guide, dict):
        raise ValueError("unresolved guide choices")
    roots = {"src/" + name: value for name, value in snapshot.review()["sources"].items()}
    seeds = {"seed/" + name: value for name, value in reviewed_seed.HASHES.items()}
    snapshot.inventory(tree, {**roots, **seeds})
    return dict(grammar=grammar, specification=spec, roots=roots, seeds=seeds, examples=examples, guide=guide)


def discovery(tree):
    # Keep the assembled sources, tools and documentation intact while adding
    # the original suite, its fixtures and the files read by checkout tests.
    for folder in ("tests", "tools", "docs", "milestones"):
        for source in (ROOT / folder).rglob("*"):
            if not source.is_file() or "__pycache__" in source.parts:
                continue
            dest = tree / source.relative_to(ROOT)
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(source, dest)
            elif folder == "tests" and source.read_bytes() != dest.read_bytes():
                raise ValueError(("changed staged test", dest))
    for name in ("README.md", ".github/workflows/bootstrap.yml"):
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tree / name)
    before = {folder: rehearsal.snapshot(tree / folder)
              for folder in ("src", "seed", "tests", "docs", "examples", "tools", "milestones", ".github")}
    subprocess.run([sys.executable, "-B", "tests/discovery_replay.py", "--assembled"],
                   cwd=tree, check=True, timeout=240, stdout=subprocess.PIPE)
    if any(rehearsal.snapshot(tree / folder) != items for folder, items in before.items()):
        raise ValueError("assembled discovery modified inputs")
    return json.loads((tree / "build/discovery.json").read_bytes())
