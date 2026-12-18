"""Prepare an ordinary Makefile checkout from reviewed text inputs alone."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import reviewed_seed
import target
import target_snapshot as snapshot
from target_c import uppercase_version

ROOT = target.ROOT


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
    files["VERSION"] = (uppercase_version() + "\n").encode()
    for name, data in kit.items():
        if name.startswith("tools/target/") and name.endswith(".h"):
            files["src/" + Path(name).name] = data
    keywords = json.loads(kit["docs/keywords.json"])
    files["src/keywords.inc"] = "".join(json.dumps(k["keyword"]) + ",\n" for k in keywords).encode()
    files["read_id.arn"] = (target.OVERLAY / "read_id.arn").read_bytes()
    snapshot.write_new(tree, files)
    for dest, name in (("src", "fallback.patch"), ("src", "inventory.patch"), ("tools", "seed.patch")):
        subprocess.run(["patch", "-s", "-f", "-F", "0", "-p1", "-i", target.OVERLAY / name],
                       cwd=tree / dest, check=True)
    (tree / "src/arnie.c").rename(tree.parent / "arnie.c")
    for name, data in snapshot.inventory(upper, snapshot.review()["sources"]).items():
        out = tree / "src" / name
        out.parent.mkdir(exist_ok=True)
        with out.open("xb") as stream:
            stream.write(data)
    snapshot.write_new(tree / "seed", snapshot.inventory(upper, reviewed_seed.HASHES))


def run(work, choices):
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
    subprocess.run([sys.executable, "-B", ROOT / "tests/rehearsal_offline.py"],
                   cwd=tree, env=env, check=True)
