"""Prepare an ordinary Makefile checkout from reviewed text inputs alone."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import dual
import reviewed_seed
import target
import target_snapshot as snapshot
from target_c import uppercase_version

ROOT = target.ROOT


def entry(source, name):
    signature = b"int main(int argc, char **argv)"
    if source.count(signature) != 1:
        raise ValueError("unexpected default entry point")
    return source.replace(signature, signature.replace(b"main", name))


def compatibility(tree, kit):
    # Only text enters either build. Both handwritten compilers stay outside
    # the checkout until the seedless fallback exercise restores them.
    legacy = {k: v for k, v in kit.items() if k in ("Makefile", "VERSION") or k.startswith("src/")}
    legacy.update(snapshot.inventory(ROOT, reviewed_seed.legacy_sources(snapshot.review())))
    legacy["src/host.py"] = (ROOT / "src/host.py").read_bytes()
    legacy["src/default.c"] = entry((ROOT / "src/default.c").read_bytes(), b"legacy_main")
    legacy["aliases.h"] = dual.legacy_aliases(legacy["src/native.h"].decode()).encode()
    (tree.parent / "legacy.c").write_bytes(legacy.pop("src/arnie.c"))
    snapshot.write_new(tree / "legacy", legacy)
    data = snapshot.checked(ROOT / "seed/manifest.json", reviewed_seed.LEGACY_MANIFEST)
    seeds = snapshot.inventory(ROOT / "seed", json.loads(data)["sha256"])
    snapshot.write_new(tree / "seed/legacy", {**seeds, "manifest.json": data})
    subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", target.OVERLAY / "offline.patch"],
                   cwd=tree, check=True)


def prepare(tree, upper):
    kit = snapshot.inventory(ROOT, snapshot.review()["recovery"])
    files = {k: v for k, v in kit.items() if k == "Makefile" or k.startswith("src/")}
    for name in ("src/default.c", "src/host.py", "tools/seed.py", "tools/target_snapshot.py",
                 "tools/reviewed_seed.py", snapshot.REVIEW, "tests/milestones/0.24.0.sh"):
        files[name] = (ROOT / name).read_bytes()
    # The mixed driver embeds comparison.h through arnie.c. The ordinary
    # links and exported host consume the same runner through independent.c.
    for host in ("src/independent.c", "src/arnie.c"):
        files[host] = b"#define ARNIE_UPPERCASE 1\n" + files[host]
    files["offline.mk"] = (target.OVERLAY / "offline.mk").read_bytes()
    files["src/offline_selector.h"] = (target.OVERLAY / "offline_selector.h").read_bytes()
    files["src/default.c"] = (entry(files["src/default.c"], b"uppercase_main")
                              + b'\n#include "offline_selector.h"\n')
    files["src/arnie.c"] = (b"#ifdef ARNIE_TOKENS\n#define main uppercase_main\n#endif\n"
                            + files["src/arnie.c"]
                            + b'\n#ifdef ARNIE_TOKENS\n#undef main\n#include "offline_selector.h"\n#endif\n')
    files["VERSION"] = (uppercase_version() + "\n").encode()
    for name, data in kit.items():
        if name.startswith("tools/target/") and name.endswith(".h"):
            files["src/" + Path(name).name] = data
    keywords = json.loads(kit["docs/keywords.json"])
    files["src/keywords.inc"] = "".join(json.dumps(k["keyword"]) + ",\n" for k in keywords).encode()
    files["read_id.arn"] = (target.OVERLAY / "read_id.arn").read_bytes()
    snapshot.write_new(tree, files)
    for dest, name in (("src", "fallback.patch"), ("src", "fallback_runtime.patch"),
                       ("src", "inventory.patch"), ("tools", "seed.patch")):
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", target.OVERLAY / name],
                       cwd=tree / dest, check=True)
    (tree / "src/arnie.c").rename(tree.parent / "arnie.c")
    for name, data in snapshot.inventory(upper, snapshot.review()["sources"]).items():
        out = tree / "src" / name
        out.parent.mkdir(exist_ok=True)
        with out.open("xb") as stream:
            stream.write(data)
    snapshot.write_new(tree / "seed", snapshot.inventory(upper, reviewed_seed.HASHES))
    compatibility(tree, kit)


def run(work, choices, *, history=False, discovery=False, assembly=None):
    review = snapshot.review()
    snapshot.checked(choices, review["choices"])
    snapshot.inventory(ROOT, review["export"])
    tree = work / "checkout"
    # Remove the generator and its object files before invoking ordinary make.
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "src"
        upper = stage / "uppercase"
        upper.mkdir(parents=True)
        target.prepare(stage)
        target.self_host(stage, upper, choices)
        prepare(tree, upper)
    env = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}
    manifest = subprocess.check_output(["python3", "tools/reviewed_seed.py"], cwd=tree, env=env)
    (tree / "seed/manifest.json").write_bytes(manifest)
    flags = ["--assemble", assembly] if assembly else []
    if assembly and discovery:
        flags.append("--discovery")
    subprocess.run([sys.executable, "-B", ROOT / "tests/rehearsal_offline.py", *flags],
                   cwd=tree, env=env, check=True, stdout=subprocess.PIPE if history or discovery else None)
    if history or discovery:
        flags = ["--discovery"] if discovery else []
        if assembly and discovery:
            flags.append("--assembled")
        result = subprocess.run([sys.executable, "-B", ROOT / "tests/history_replay.py", *flags],
                                cwd=tree, env=env, check=True, stdout=subprocess.PIPE if assembly else None)
        if assembly:
            report = json.loads(result.stdout)
            report["assembly"] = json.loads((work / "assembly.json").read_bytes())
            if discovery:
                stage = report["assembly"]["discovery"]
                if stage["groups"] != report["groups"] or stage["outer"] != report["outer"]:
                    raise ValueError("assembled discovery inventory changed")
                all_ids = {name for ids in report["groups"].values() for name in ids}
                if set(stage["passed"] + report["passed"]) != all_ids - set(report["outer"]):
                    raise ValueError("incomplete assembly discovery")
            print(json.dumps(report, sort_keys=True))
