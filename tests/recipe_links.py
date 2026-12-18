"""Exercise the real Make recipes, including the seedless mixed link."""
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def check(tree, seeds, *, uppercase):
    scanner, mixed = "build/scanner", "build/mixed"
    programs = [ROOT / "examples/namemode.arn", ROOT / "tools/target/namemode.arn"]
    good, bad = programs[uppercase], programs[not uppercase]
    module = "SYNTAX" if uppercase else "syntax"
    member = "names.arn" if uppercase else "checker.arn"

    def run(*args, status=0, error=b""):
        result = subprocess.run(args, cwd=tree, capture_output=True, timeout=120)
        if (result.returncode != status or (error and error not in result.stderr)
                or (not error and result.stderr) or (status and result.stdout)):
            raise ValueError((args, result.returncode, result.stderr[:700]))
        return result.stdout

    def inputs():
        return {path: path.read_bytes() for base in (tree / "src", seeds)
                for path in base.rglob("*") if path.is_file()}

    def semantics():
        if run(mixed, "--build-info") != b"driver=arnie scanner=arnie checker=c emitter=c\n":
            raise ValueError("mixed provenance")
        tokens = run(scanner, good)
        if not tokens or tokens != run(mixed, "tokens", good):
            raise ValueError("different token streams")
        for command in ((scanner, "check-arnie", "."), (mixed, "check")):
            run(*command, good)
            run(*command, bad, status=1, error=b"E004")
        if run(mixed, "run", good) != b"items 42\n":
            raise ValueError("mixed execution")
        run(mixed, "emit-c", "src/driver.arn", status=1, error=b"driver")
        for unit, mode, action in (("scanner", "scanner-ir", "emit-c"),
                                   ("driver", "driver-project-ir", "driver-c")):
            source = "src/" + unit + ".arn"
            if run(mixed, mode, source) != (seeds / (unit + ".c")).read_bytes():
                raise ValueError(("Arnie translation", unit))
            expected = (tree / "build" / (unit + ".c")).read_bytes()
            if not expected or run(mixed, action, source) != expected:
                raise ValueError(("handwritten translation", unit))
        report = json.loads(run(mixed, "conformance"))
        if report != {"cases": 12 if uppercase else 11, "divergences": []}:
            raise ValueError(("wrong mixed corpus", report))

    original = inputs()
    run("make", "-s", scanner, mixed)
    semantics()
    artifacts = [tree / name for name in (scanner, mixed, "build/scanner.o", "build/driver.o")]
    stamps = [path.stat().st_mtime_ns for path in artifacts]
    time.sleep(max(0, int(max(stamps) / 1e9) + 1 - time.time()))
    (tree / "src" / module / member).touch()
    run("make", "-s", scanner, mixed)
    if any(path.stat().st_mtime_ns <= before for path, before in zip(artifacts, stamps)):
        raise ValueError("incomplete scanner or mixed relink")
    semantics()
    if inputs() != original:
        raise ValueError("recipe changed source or seed bytes")
