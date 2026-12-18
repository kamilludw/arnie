"""Run from the disposable checkout, with no compiled host or installed Arnie."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import offline_legacy
import incremental
import recipe_links
import rehearsal_roots


def run(*args, status=0):
    result = subprocess.run(args, capture_output=True, timeout=180)
    if result.returncode != status:
        raise ValueError((args, result.returncode, result.stdout[-200:], result.stderr[-500:]))
    return result


def reject(path, data):
    original = path.read_bytes()
    try:
        path.write_bytes(data)
        result = run("make", "-s", "seed-integrity", status=2)
        if b"seed manifest mismatch" not in result.stderr:
            raise ValueError(result.stderr)
    finally:
        path.write_bytes(original)


def reject_extra(target):
    path = Path("legacy/src/syntax/unreviewed.arn")
    with path.open("xb") as source:
        source.write(b"# extra source\n")
    try:
        p = run("make", "-s", target, status=2)
        if b"unreviewed legacy sources" not in p.stderr:
            raise ValueError(p.stderr)
    finally:
        path.unlink()


def check():
    root = Path.cwd()
    if Path("build").exists() or list(root.rglob("*.o")) or Path("src/arnie.c").exists():
        raise ValueError("expected a clean checkout without handwritten compiler or objects")
    metadata = Path("seed/manifest.json")
    info = json.loads(metadata.read_bytes())
    stale = json.loads((rehearsal_roots.ROOT / "seed/manifest.json").read_bytes())
    stale["sha256"] = info["sha256"]
    reject(metadata, (json.dumps(stale, indent=2, sort_keys=True) + "\n").encode())
    if info["generator"] != "0.24.0+names.uppercase" or info["translations"] != 2:
        raise ValueError("wrong generator")
    review = (rehearsal_roots.ROOT / "tools/target/snapshot.json").read_bytes()
    if (info["review_sha256"] != hashlib.sha256(review).hexdigest()
            or info["source_sha256"] != json.loads(review)["sources"]):
        raise ValueError("stale source provenance")
    for unit in ("scanner", "driver"):
        path = Path("seed", unit + ".c")
        changed = path.read_bytes() + b" "
        reject(path, changed)
        original = path.read_bytes()
        try:
            path.write_bytes(changed)
            forged = json.loads(metadata.read_bytes())
            forged["sha256"][path.name] = hashlib.sha256(changed).hexdigest()
            reject(metadata, (json.dumps(forged, indent=2, sort_keys=True) + "\n").encode())
        finally:
            path.write_bytes(original)
    for name in info["source_sha256"]:
        path = Path("src", name)
        reject(path, path.read_bytes() + b" ")
    for name in ("seed/legacy/manifest.json", "seed/legacy/scanner.c", "seed/legacy/driver.c",
                 "legacy/src/scanner.arn", "legacy/src/driver.arn", "legacy/src/syntax/checker.arn"):
        source = Path(name)
        reject(source, source.read_bytes() + b" ")
    reject_extra("seed-integrity")
    if Path("legacy/src/arnie.c").exists():
        raise ValueError("unexpected handwritten legacy compiler")
    run("make", "-s")
    incremental.check(root, ["src/" + name for name in info["source_sha256"]])
    if Path("build/bootstrap").exists():
        raise ValueError("unexpected bootstrap")
    for name in ("scanner.c", "driver.c"):
        run("cmp", "seed/" + name, "build/stage/" + name)
    for binary in ("build/seed", "build/arnie"):
        rehearsal_roots.check(root / binary, root)
        offline_legacy.exercise(root / binary, False)
    # A self-comparison over the legacy corpus can return zero divergences
    # while rejecting every lowercase declaration. Require the actual count.
    expected = {"cases": 12, "divergences": []}
    reports = {name: json.loads(run(name, "conformance").stdout)
               for name in ("build/seed", "build/arnie")}
    if any(report != expected for report in reports.values()):
        raise ValueError(reports)
    Path("build/export.c").write_bytes(run("build/arnie", "independent-host").stdout)
    run("cc", "-std=c17", "build/export.c", "build/arnie-scanner.o", "build/arnie-driver.o",
        "-o", "build/export")
    if json.loads(run("build/export", "conformance").stdout) != expected:
        raise ValueError("wrong corpus in exported host")
    Path("legacy.arn").write_text("IT'S SHOWTIME\n    STAY HERE value = 42\n    TALK TO THE HAND value\n")
    if b"E004" not in run("build/arnie", "check", "legacy.arn", status=1).stderr:
        raise ValueError("wrong grammar")
    if sys.argv[1:2] == ["--assemble"]:
        sys.path.insert(0, str(rehearsal_roots.ROOT / "tools"))
        import assembly
        report = assembly.run(root, Path(sys.argv[2]))
        if sys.argv[3:] == ["--discovery"]:
            report["discovery"] = assembly.discovery(root)
        run("make", "-s", "seed-integrity")
        (root.parent / "assembly.json").write_text(json.dumps(report))
    Path("build").rename(root.parent / "ordinary")
    Path("seed").rename(root.parent / "reference")
    Path("legacy/build").rename(root.parent / "legacy-build")
    (root.parent / "arnie.c").rename("src/arnie.c")
    (root.parent / "legacy.c").rename("legacy/src/arnie.c")
    run("make", "-s", "fallback")
    if run("build/bootstrap", "--build-info").stdout != b"driver=c scanner=c checker=c emitter=c\n":
        raise ValueError("wrong fallback")
    if run("build/bootstrap", "run", "read_id.arn").stdout != b"42\n":
        raise ValueError("wrong example output")
    if b"E004" not in run("build/bootstrap", "check", "legacy.arn", status=1).stderr:
        raise ValueError("wrong fallback grammar")
    reject_extra("legacy/build/bootstrap")
    recipe_links.check(root, root.parent / "reference", uppercase=True)
    offline_legacy.exercise(root / "build/mixed", True)
    print(json.dumps(dict(generator=info["generator"], source_checks=len(info["source_sha256"]),
                          seed_checks=5, regression_runs=2, fallback=True)))


if __name__ == "__main__":
    check()
