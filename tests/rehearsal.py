"""Exercise a disposable uppercase-default link on every checked-in example."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
LEGACY = "--names=legacy"


def snapshot(base):
    return {p.relative_to(base): hashlib.sha256(p.read_bytes()).digest()
            for p in base.rglob("*") if p.is_file()}


def run(binary, cwd, *args, expected=b"", code=0, error=b""):
    p = subprocess.run([binary, *args], cwd=cwd, capture_output=True, timeout=30, input=b"")
    assert (p.returncode, p.stdout) == (code, expected), (args, p.returncode, p.stdout[:150], p.stderr[:250])
    if error is not None:
        assert p.stderr == error, (args, p.stderr[:250])
    return p.stderr


def controls(binary, root):
    path = root / "control.arn"
    # The same path and no selector must accept only the target spelling.
    for mode, name in [((), "VALUE"), ((LEGACY,), "value")]:
        body = f"IT'S SHOWTIME\n    STAY HERE {name} = 42\n    TALK TO THE HAND {name}\n"
        path.write_text(body)
        run(binary, root, *mode, "run", path, expected=b"42\n")
        wrong = () if mode else (LEGACY,)
        err = run(binary, root, *wrong, "check", path, "--json", code=1, error=None)
        assert json.loads(err)["code"] == "E004", err
        run(binary, root, *wrong, "fmt", path, code=1, error=None)
        assert path.read_text() == body
        for op, reason in [("+ 1", "integer overflow"), (f"/ ({name} - {name})", "division by zero")]:
            path.write_text(f"IT'S SHOWTIME\n    LIQUID METAL {name} = 9223372036854775807\n"
                            f"    TALK TO THE HAND {name} {op}\n")
            run(binary, root, *mode, "run", path, code=1, error=f"line 3: {reason}\n".encode())


def preview(source, destination, review):
    args = [sys.executable, "-B", ROOT / "tools/naming.py", "preview", source,
            "--against", destination]
    if review.is_file():
        args.extend(["--choices", review])
    result = subprocess.run(args, capture_output=True, timeout=60)
    assert not result.returncode and not result.stderr, (source, result.stdout[:800], result.stderr)
    plan = json.loads(result.stdout)
    assert not plan["issues"], plan
    return plan


def rehearse(binary, root):
    controls(binary, root)
    sources = ROOT / "examples"
    goldens = ROOT / "tests/output"
    reviews = ROOT / "tools/example-choices"
    legacy, staged = root / "legacy/examples", root / "uppercase/examples"
    programs = sorted(sources.glob("*.arn"))
    names = {p.stem for p in programs}
    assert len(programs) >= 109 and names == {p.stem for p in goldens.glob("*.txt")}
    assert {p.stem for p in reviews.glob("*.json")} <= names
    for file in sources.rglob("*.arn"):
        copy = legacy / file.relative_to(sources)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(file.read_bytes())
    before = snapshot(legacy)
    staged.mkdir(parents=True)
    counts = dict(examples=len(programs), reviews=0, repeat_previews=0, uppercase_runs=0, legacy_runs=0)
    for entry in programs:
        review = reviews / (entry.stem + ".json")
        counts["reviews"] += int(review.is_file())
        plan = preview(legacy / entry.name, staged, review)
        for name, text in plan["files"].items():
            path = staged / name
            assert staged.resolve() in path.resolve().parents, name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(text.encode())
    migrated = snapshot(staged)
    assert {Path(str(p.parent).upper()) / p.name for p in before} == set(migrated)
    for entry in programs:
        review = reviews / (entry.stem + ".json")
        again = preview(legacy / entry.name, staged, review)
        assert again == dict(files={}, issues=[], moves=[]), (entry, again)
        counts["repeat_previews"] += 1
        expected = (goldens / (entry.stem + ".txt")).read_bytes()
        for directory, mode, key in [(staged, (), "uppercase_runs"), (legacy, (LEGACY,), "legacy_runs")]:
            src = Path("examples", entry.name)
            run(binary, directory.parent, *mode, "fmt", src, "--check")
            run(binary, directory.parent, *mode, "run", src, expected=expected)
            counts[key] += 1
    assert before == snapshot(legacy) and migrated == snapshot(staged)
    return counts


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(rehearse(Path(sys.argv[1]).resolve(), Path(tmp)), sort_keys=True))
