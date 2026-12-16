"""Check milestone history and replay the same regression against both compilers."""
import argparse
import re
import subprocess as sp
import tempfile
from pathlib import Path

HEADER = re.compile(r"^## (\S+) · .+$", re.M)


def version(text):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}\n?", text):
        raise ValueError("expected MAJOR.MINOR.PATCH")
    return tuple(map(int, text.split(".")))


def notes(text, number):
    headers = list(HEADER.finditer(text))
    matches = [i for i, h in enumerate(headers) if h[1] == number]
    if len(matches) != 1:
        raise ValueError("expected exactly one history entry for " + number)
    i = matches[0]
    end = headers[i+1].start() if i+1 < len(headers) else len(text)
    body = text[headers[i].end():end].strip()
    if not body:
        raise ValueError("empty release notes")
    return body


def validate_history(text, number):
    numbers = HEADER.findall(text)
    versions = [version(n) for n in numbers]
    if not numbers or numbers[0] != number or sorted(set(versions), reverse=True) != versions:
        raise ValueError("history must start with VERSION and descend without duplicates")
    for n in numbers:
        notes(text, n)


def check_commits(commits, number):
    target = f"tests/milestones/{number}.sh"
    red = implementation = False
    changed = set()
    for files in commits:
        changed.update(files)
        if target in files:
            if red or not all(p.startswith("tests/") for p in files):
                raise ValueError("commit the milestone test alone before implementation and keep it unchanged")
            red = True
        if any(p.startswith("src/") for p in files):
            if not red:
                raise ValueError("compiler changed before regression test")
            implementation = True
    if not implementation or not {"docs/guide.md", "docs/history.md", "VERSION"} <= changed:
        raise ValueError("missing compiler work, guide, history or version")


def check_replay(old_status, old_output, new_status):
    if old_status != 1 or not re.search(r"^RED: \S", old_output, re.M) or new_status:
        raise ValueError("expected a specific RED failure on previous version and success on candidate")


def git(*args):
    return sp.check_output(["git", *args], text=True).strip()


def replay(base, number):
    span = base + "..HEAD"
    commits = git("rev-list", "--reverse", "--no-merges", span).splitlines()
    check_commits([set(git("diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames", c).splitlines())
                   for c in commits], number)
    test = f"tests/milestones/{number}.sh"
    with tempfile.TemporaryDirectory() as directory:
        archive = sp.check_output(["git", "archive", base])
        sp.run(["tar", "-xf", "-", "-C", directory], input=archive, check=True)
        sp.run(["make", "-C", directory], check=True)
        old = sp.run(["sh", test, directory + "/build/arnie"], text=True,
                     stdout=sp.PIPE, stderr=sp.STDOUT, timeout=120)
        print(old.stdout)
        new = sp.run(["sh", test, str(Path("build/arnie").resolve())], timeout=120)
        check_replay(old.returncode, old.stdout, new.returncode)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--notes")
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args()
    raw = Path("VERSION").read_text()
    version(raw)
    number = raw.strip()
    text = Path("docs/history.md").read_text()
    validate_history(text, number)
    if args.notes:
        print(notes(text, args.notes))
    if args.gate:
        tags = git("tag", "--merged", "HEAD", "--list", "v*").splitlines()
        latest = max((t[1:] for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+", t)), key=version)
        if latest == number:
            if git("diff", "--name-only", "v"+latest, "HEAD", "--", "src"):
                raise ValueError("compiler changes require a new milestone version")
            return
        if version(number) <= version(latest):
            raise ValueError("version must advance")
        if HEADER.findall(text)[1:2] != [latest]:
            raise ValueError("keep the previous release immediately below the new release")
        replay("v"+latest, number)


if __name__ == "__main__":
    main()
