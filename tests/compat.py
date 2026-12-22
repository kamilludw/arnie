"""Check directional API comparisons on validated source trees."""
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def compare(old, new, expected="", error=None):
    result = subprocess.run([sys.argv[1], "compat", old, new], text=True,
                            capture_output=True, timeout=30)
    status = 2 if error else int("breaking " in expected)
    assert result.returncode == status, result
    assert result.stdout == expected, result
    assert (error in result.stderr if error else not result.stderr), result


api = """## A record.
TURN IT ON WHAT'S IN THIS ITEM
    ID: int

## A reader.
TURN IT ON TRUST ME READER
    LEARN IT WELL READ(INDEX: int) int

## A state.
TURN IT ON WHAT THE HELL ARE YOU STATE
    FOUND(int)
    MISSING

## A lookup.
TURN IT ON LEARN IT WELL GET(N: int) int
    TAKE IT BACK N

LEARN IT WELL SECRET() int
    TAKE IT BACK 42
"""

with TemporaryDirectory() as directory:
    root = Path(directory)
    old, new = root / "old.arn", root / "new.arn"
    old.write_text(api)
    new.write_text(api.replace("INDEX", "OFFSET").replace("42", "7")
                   .replace("GET(N:", "GET(X:").replace("BACK N", "BACK X"))
    compare(old, new)
    new.write_text(api.replace("ID: int", "ID: string")
                   .replace("FOUND(int)\n    MISSING", "FOUND(string)")
                   .replace("TURN IT ON LEARN", "LEARN")
                   .replace("READ(INDEX: int) int", "READ(INDEX: int) string\n    LEARN IT WELL SIZE() int"))
    compare(old, new, """breaking GET function removed
breaking ITEM.ID field int -> string
breaking READER.READ signature (int) -> int => (int) -> string
breaking READER.SIZE method added
breaking STATE.FOUND payload (int) -> (string)
breaking STATE.MISSING case removed
""")
    new.write_text(api.replace("BACK N", 'BACK "wrong"'))
    compare(old, new, error="E022")
    new.write_text("!\n")
    compare(new, old, error="E003")
    compare(old, root / "absent.arn", error="absent.arn")

    callback = """## Apply once.
TURN IT ON LEARN IT WELL APPLY(F: (int) => int) int
    TAKE IT BACK F(42)
"""
    old.write_text(callback)
    new.write_text(callback.replace("ON LEARN", "ON DO IT LEARN").replace("F: (", "F: DO IT ("))
    compare(old, new, """breaking APPLY effect pure -> DO IT
breaking APPLY signature ((int) => int) -> int => (DO IT(int) => int) -> int
""")

    project = root / "project"
    shutil.copytree("examples/versions", project)
    manifest = project / "arnie.mod"
    manifest.write_text(manifest.read_text().replace("2.0.0", "1.10.0"))
    selected = project / "registry/MATHS/1.9.0/version.arn"
    selected.write_text(selected.read_text().replace("MINOR", "SMALL"))
    main = project / "main.arn"
    main.write_text(main.read_text().replace("MINOR", "SMALL"))
    compare("examples/versions", main, """metadata require MATHS >=1.0.0 <2.0.0 -> >=1.0.0 <1.10.0
metadata selected MATHS 1.10.0 -> 1.9.0
breaking MATHS.MINOR function removed
additive MATHS.SMALL function added
""")

    (project / "message.txt").write_text("hello")
    manifest.write_text(manifest.read_text() + "asset message.txt\n")
    compare(project, "examples/versions", """metadata asset message.txt removed
metadata require MATHS >=1.0.0 <1.10.0 -> >=1.0.0 <2.0.0
metadata selected MATHS 1.9.0 -> 1.10.0
additive MATHS.MINOR function added
breaking MATHS.SMALL function removed
""")

    if "--measure" in sys.argv:
        for count in (1, 100, 500):
            text = "".join(f"## Return a value.\nTURN IT ON LEARN IT WELL F{i}() int\n    TAKE IT BACK {i}\n\n"
                           for i in range(count))
            old.write_text(text)
            new.write_text(text + "## Extra.\nTURN IT ON LEARN IT WELL EXTRA() int\n    TAKE IT BACK 0\n")
            samples = []
            for _ in range(10):
                start = perf_counter()
                compare(old, new, "additive EXTRA function added\n")
                samples.append(1000 * (perf_counter() - start))
            print(count, round(median(samples[1:]), 3), "ms")
