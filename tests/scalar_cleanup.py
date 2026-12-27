"""Count native list element visits through shared and exclusive truncation."""
from pathlib import Path
import subprocess
import sys
import tempfile

from call_updates import run

source = """WHAT THE HELL ARE YOU COLOR
    RED
    BLUE

WHAT THE HELL ARE YOU FLAG
    OFF
    ON(int)

WHAT'S IN THIS POINT
    X: int

WHAT THE HELL ARE YOU LABEL
    NONE
    NAME(string)

WHAT'S IN THIS BOX
    LABELS: [LABEL]

IT'S SHOWTIME
    STAY HERE X = ITEM
    LIQUID METAL XS = [X, X, X]
    STAY HERE OLD = XS
    XS = XS[0..2]
    XS = XS[0..1]
    XS = list.append(XS, XS[0])
    XS = list.put(XS, 0, XS[1])
    TALK TO THE HAND OLD[2] == X
    TALK TO THE HAND XS[1] == X
    XS = XS[0..0]
    TALK TO THE HAND list.length(XS)
"""
# Three literal writes, two shared prefix copies, one append and one put.
# The exclusive truncations drop one and two slots, put drops one and OLD
# drops three. Nested lists and maps each own one additional element.
cases = [
    ("42", 0), ("AFFIRMATIVE", 0), ("3.5", 0), ("POINT(X = 1)", 0),
    ("COLOR.RED", 0), ("FLAG.OFF", 0), ("FLAG.ON(2)", 0),
    ('string.concat("a", "!")', 7), ('bytes.encode("ab")', 7),
    ('LABEL.NAME(string.concat("a", "!"))', 7),
    ('BOX(LABELS = [LABEL.NAME(string.concat("a", "!"))])', 8),
    ('{"k": string.concat("a", "!")}', 8),
]


def probe(compiler, path, item):
    program = source.replace("ITEM", item)
    if item.startswith("{"):
        program = program.replace("] == X", ']["k"] != NO CHANCE')
    path.write_text(program)
    run(compiler, "fmt", path, "--check")
    assert run(compiler, "fmt", path, "--stdout") == path.read_bytes()
    code = run(compiler, "emit-c", path)
    assert code == run(compiler, "emit-c", path)
    marker = b"static void element_arc(int type,void *item,int retain){"
    assert code.count(marker) == 1
    unit = path.with_suffix(".c")
    unit.write_bytes(b"#define main entry\nstatic unsigned keeps, drops;\n" +
                     code.replace(marker, marker + b"if(retain) ++keeps; else ++drops;") + b"""
#undef main
int main(void) {
    if (entry()) return 2;
    printf("%u %u\\n",keeps,drops);
}
""")
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-DARNIE_LIST_STATS",
        "-fsanitize=address,undefined", "-fno-sanitize-recover=all", unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
    assert b" live=0 live_bytes=0 " in p.stderr, p
    if item == "42":
        # One shared copy of two integers. Appending after truncation reuses
        # the vacated slot only when the initialized count was reset too.
        assert b"LIST copied_bytes=16 capacity_changes=3\n" in p.stderr, p
    assert p.stdout.splitlines()[:-1] == [b"AFFIRMATIVE", b"AFFIRMATIVE", b"0"], p
    return tuple(map(int, p.stdout.splitlines()[-1].split()))


with tempfile.TemporaryDirectory() as folder:
    compiler = Path(sys.argv[1]).resolve()
    path = Path(folder) / "cleanup.arn"
    for expr, error in [("XS[0..]", "E004"), ("XS[0..NEGATIVE]", "E010")]:
        path.write_text(source.replace("ITEM", "1").replace("XS[0..2]", expr))
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    results = [(item, probe(compiler, path, item), (n, n)) for item, n in cases]
    failures = [row for row in results if row[1] != row[2]]
    assert not failures, failures
