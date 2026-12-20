"""Native filesystem contracts, including ownership on error."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, code=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command.split(), path], text=True, capture_output=True)
    if code:
        assert p.returncode == 1 and code in p.stderr, p
    else:
        assert not p.returncode and not p.stderr, p.stderr
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    source = """LEARN IT WELL CHILD(A: string, B: string) string
    TAKE IT BACK ioJoin(A, B)

DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK A

IT'S SHOWTIME
    STAY HERE _, ARG = ioReader("absent")
    WHAT IF THIS IS A DREAM ARG != NO CHANCE
        TALK TO THE HAND ARG == IoError.Open
    STAY HERE FILE = CHILD(MARK("tree"), MARK("東京"))
    TALK TO THE HAND FILE
    TALK TO THE HAND CHILD("/", "x")
    TALK TO THE HAND CHILD("", "x")
    TALK TO THE HAND CHILD("base", "/root")
    TALK TO THE HAND CHILD("base/", "")
    STAY HERE ERR = ioReplace(FILE, bytes.encode(""))
    TALK TO THE HAND ERR == NO CHANCE
    STAY HERE SIZE, BAD = ioSize(FILE)
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TALK TO THE HAND SIZE
    STAY HERE KIND, PROBLEM = ioKind("tree/b")
    WHAT IF THIS IS A DREAM PROBLEM == NO CHANCE
        TALK TO THE HAND KIND
    STAY HERE ITEMS, FAILURE = ioDirectory("tree")
    WHAT IF THIS IS A DREAM FAILURE == NO CHANCE
        TALK TO THE HAND string.join(ITEMS, "|")
    STAY HERE NONE, EMPTY = ioDirectory("tree/a")
    WHAT IF THIS IS A DREAM EMPTY == NO CHANCE
        TALK TO THE HAND list.length(NONE)
    STAY HERE _, INVALID = ioDirectory("invalid")
    WHAT IF THIS IS A DREAM INVALID != NO CHANCE
        TALK TO THE HAND INVALID == IoError.Encoding
    STAY HERE _, MISSING = ioSize("absent")
    WHAT IF THIS IS A DREAM MISSING != NO CHANCE
        TALK TO THE HAND MISSING == IoError.Open
    STAY HERE FAIL = ioReplace("tree/a", bytes.encode("data"))
    WHAT IF THIS IS A DREAM FAIL != NO CHANCE
        TALK TO THE HAND FAIL == IoError.Write
    STAY HERE ZERO = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM ZERO != NO CHANCE
        STAY HERE WRONG = ioReplace(ZERO, bytes.encode(""))
        WHAT IF THIS IS A DREAM WRONG != NO CHANCE
            TALK TO THE HAND WRONG == IoError.Path
"""
    invoke("check", """IT'S SHOWTIME
    STAY HERE ERR = ioReplace("東京", bytes.encode("new"))
    TALK TO THE HAND ERR == NO CHANCE
    STAY HERE BAD = ioReplace("missing/東京", bytes.encode("new"))
    TALK TO THE HAND BAD == IoError.Open
""", "5:22: E010: check against NO CHANCE")
    canonical = invoke("fmt --stdout", source)
    assert invoke("fmt --stdout", canonical) == canonical
    c = invoke("emit-c", canonical)
    (root / "tree/a").mkdir(parents=True)
    (root / "tree/b").symlink_to("a")
    (root / "invalid").mkdir()
    (root / "invalid/a").touch()
    # APFS rejects invalid names at creation. Simulate one at the directory boundary.
    c = c.replace("#include <dirent.h>", r"""#include <dirent.h>
static struct dirent *read_name(DIR *dir) {
    struct dirent *entry = readdir(dir);
    if (entry && !strcmp(entry->d_name,"bad")) entry->d_name[0] = (char)255;
    return entry;
}
#define readdir read_name""")
    (root / "invalid/bad").touch()
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "prog"], input=c, text=True, check=True)
    p = subprocess.run(["./prog"], cwd=root, capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == [
        "AFFIRMATIVE", "tree", "東京", "tree/東京", "/x", "x", "/root", "base/",
        "AFFIRMATIVE", "0", "link", "a|b|東京", "0", *["AFFIRMATIVE"]*4], p
    assert "live=0" in p.stderr and "bytes=0" in p.stderr, p.stderr
    assert sorted(f.name for f in (root / "tree").iterdir()) == ["a", "b", "東京"]
    for line, code in [('STAY HERE _, _ = ioDirectory(1)', 'E010'),
                       ('STAY HERE DATA, _ = ioDirectory(".")', 'E020'),
                       ('STAY HERE DATA, ERR = ioSize(".")\n    TALK TO THE HAND DATA', 'E010'),
                       ('STAY HERE _ = ioReplace("x", "")', 'E010'),
                       ('STAY HERE _ = ioJoin("")', 'E021'),
                       ('STAY HERE _ = ioJoin("", )', 'E004: expected identifier')]:
        invoke("check", "IT'S SHOWTIME\n    " + line + "\n", code)
    invoke("check", """LEARN IT WELL SIZE() int
    STAY HERE _, _ = ioSize(".")
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND 1
""", "E018")

example = Path("examples/filesystem/inspect.arn")
golden = Path("tests/output/inspect.txt").read_bytes()
subprocess.run([sys.argv[1], "fmt", example, "--check"], check=True)
assert subprocess.check_output([sys.argv[1], "run", example], timeout=20) == golden

# Force the six random suffix bytes to match the requested, absent basename.
# At the commit point the destination must still be absent.
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "collision.arn"
    c = invoke("emit-c", """IT'S SHOWTIME
    STAY HERE ERR = ioReplace(".arnie.123456", bytes.encode("new"))
    TALK TO THE HAND ERR == NO CHANCE
""")
    c = c.replace("#include <unistd.h>", """#include <unistd.h>
#include <fcntl.h>
static int stage(char *name) {
    strcpy(name+strlen(name)-6,"123456");
    return open(name,O_CREAT|O_EXCL|O_RDWR,0600);
}
static int commit(const char *tmp,const char *target) {
    if (access(target,F_OK) == 0) exit(99);
    return rename(tmp,target);
}
#define mkstemp stage
#define rename commit""")
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", path.with_suffix("")],
                   input=c, text=True, check=True)
    assert subprocess.check_output(["./collision"], cwd=d) == b"AFFIRMATIVE\n"
    assert (Path(d) / ".arnie.123456").read_bytes() == b"new"
    assert "signal(SIGPIPE" not in c
