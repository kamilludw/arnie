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


def preview(source, destination, review=None, *, blocked=False):
    args = [sys.executable, "-B", ROOT / "tools/naming.py", "preview", source,
            "--against", destination]
    if review:
        args.extend(["--choices", review])
    result = subprocess.run(args, capture_output=True, timeout=60)
    assert result.returncode == int(blocked) and not result.stderr, (source, result.stdout[:800], result.stderr)
    plan = json.loads(result.stdout)
    assert bool(plan["issues"]) == blocked, plan
    return plan


def verify_reviews(legacy, staged):
    reviews = {}
    choices = 0
    for file in [ROOT / "tools/example-names.json", *sorted((ROOT / "tools/example-choices").glob("*.json"))]:
        rows = json.loads(file.read_bytes())
        assert rows, file
        name = rows[0]["path"]
        assert Path(name).name == name and name not in reviews, file
        source = legacy / name
        original = source.read_bytes()
        raw = preview(source, staged, blocked=True)
        assert raw["files"] == {} and raw["moves"] == []
        assert len(raw["issues"]) == len(rows)
        sites = set()
        for issue in raw["issues"]:
            assert issue["code"] == "collision" and len(issue["sites"]) == 2
            for site in issue["sites"]:
                assert site["path"] == name
                assert original[site["start"]:site["end"]] == site["name"].encode()
                sites.add((site["name"], site["start"], site["end"]))
        for row in rows:
            assert row["path"] == name and row["sha256"] == hashlib.sha256(original).hexdigest()
            sites.remove((row["name"], row["start"], row["end"]))
        reviews[name] = file
        choices += len(rows)
    return reviews, choices


def rehearse(binary, root, *, checkout=None):
    controls(binary, root)
    sources = ROOT / "examples"
    goldens = ROOT / "tests/output"
    legacy, staged = root / "legacy/examples", (checkout or root / "uppercase") / "examples"
    programs = sorted(sources.glob("*.arn"))
    names = {p.stem for p in programs}
    assert len(programs) >= 109 and names == {p.stem for p in goldens.glob("*.txt")}
    for file in sources.rglob("*.arn"):
        copy = legacy / file.relative_to(sources)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(file.read_bytes())
    before = snapshot(legacy)
    staged.mkdir(parents=True)
    reviews, choices = verify_reviews(legacy, staged)
    counts = dict(examples=len(programs), reviews=len(reviews), choices=choices,
                  repeat_previews=0, uppercase_runs=0, legacy_runs=0)
    for entry in programs:
        review = reviews.get(entry.name)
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
        review = reviews.get(entry.name)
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
