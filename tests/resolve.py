"""Compare the name pass with the bootstrap on small, type-correct fixtures."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(command, path, status=0):
    result = subprocess.run([sys.argv[1], command, path], capture_output=True, timeout=10)
    assert result.returncode == status, (command, path, result.stderr)
    if status:
        assert 1 <= len(result.stderr.splitlines()) <= 16
    else:
        assert not result.stderr
    return result.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "lib").mkdir()
    (root / "lib/api.arn").write_text("""## Public.
TURN IT ON LEARN IT WELL identity(x: int) int
    TAKE IT BACK x

LEARN IT WELL hidden() int
    TAKE IT BACK 1
""")
    path = root / "main.arn"
    entry = "IT'S SHOWTIME\n    "
    forward = """LEARN IT WELL first() int
    TAKE IT BACK down(4)

LEARN IT WELL down(x: int) int
    WHAT IF THIS IS A DREAM x == 0
        TAKE IT BACK x
    TAKE IT BACK down(x - 1)

"""
    branch = "WHAT IF THIS IS A DREAM AFFIRMATIVE\n        STAY HERE z = first()\n        TALK TO THE HAND z\n"
    path.write_text(forward + entry + branch + "    " + branch)
    run("check", root)
    rows = run("resolve", root)
    assert rows == run("resolve", root)
    assert rows.count(b" down 0:") == 2 and rows.count(b" z 0:") == 2
    for bad in [entry + "STAY HERE z = 0",
                entry + 'TALK TO THE HAND "{missing}"',
                forward.replace("first()", "first(first: int)").replace("down(4)", "down(first)") + entry + "TALK TO THE HAND first(4)",
                "I HAVE DETAILED FILES lib\n" + entry + "STAY HERE lib = lib.identity(1)\n    TALK TO THE HAND lib",
                entry + "TALK TO THE HAND ioRead",
                entry + "TALK TO THE HAND list",
                forward + entry + "TALK TO THE HAND down",
                entry + "STAY HERE z = z",
                entry + "LIQUID METAL z = 0\n    z = 1",
                entry + "STAY HERE z = 0\n    " + branch.replace("first()", "z"),
                forward + entry + branch + "    TALK TO THE HAND z",
                forward * 2 + entry + "TALK TO THE HAND first()",
                "I HAVE DETAILED FILES lib\n" + entry + "TALK TO THE HAND lib.hidden()",
                "I HAVE DETAILED FILES lib\n" + entry + "TALK TO THE HAND lib.missing()",
                "I HAVE DETAILED FILES lib\n" + entry + "TALK TO THE HAND 1",
                entry + "TALK TO THE HAND missing\n    " * 100]:
        path.write_text(bad.rstrip() + "\n")
        run("check", path, 1)
        run("resolve", path, 1)
    path.write_text(forward + entry + "STAY HERE first = 1\n    TALK TO THE HAND first\n")
    run("check", path, 1)
    run("resolve", path, 1)

for path in [*sorted(Path("examples").glob("*.arn")), Path("src/scanner.arn")]:
    run("check", path)
    run("resolve", path)

assert run("resolve", "examples/interpolation.arn").count(b" score 0:56") == 2
