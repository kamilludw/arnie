"""Compare aggregate IR and bootstrap semantics, including ARC on exits."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, bad=False):
    p = subprocess.run(args, capture_output=True, timeout=30)
    if bad:
        assert p.returncode == 1 and not p.stdout and b"E" in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and (not p.stderr or b" live=0 live_bytes=0 " in p.stderr), p
    return p.stdout


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    a = sys.argv[1]
    main = root / "main.arn"
    (root / "lib").mkdir()
    api = root / "lib/api.arn"
    api.write_text("""## An envelope.
TURN IT ON WHAT'S IN THIS Box
    count: int
    note: Message

## A message.
TURN IT ON WHAT THE HELL ARE YOU Message
    None
    Text (string, int)

## Pass an envelope through.
TURN IT ON LEARN IT WELL echo(box: Box) Box
    TAKE IT BACK box
""")
    original = """I HAVE DETAILED FILES lib

DO IT LEARN IT WELL layouts(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

LEARN IT WELL read(m: lib.Message) string
    HOW DO I LOOK m
        Text(s, _)
            TAKE IT BACK s
        None
            TAKE IT BACK ""

IT'S SHOWTIME
    LIQUID METAL box = lib.Box(note = lib.Message.Text(string.concat("a", "b"), layouts(1)), count = layouts(2))
    box = lib.echo(box)
    TALK TO THE HAND read(lib.echo(box).note)
    TALK TO THE HAND box.note != lib.Message.None
    HOW DO I LOOK box.note
        None
            TALK TO THE HAND 0
        Text(s, n)
            HOW DO I LOOK lib.Message.Text(s, box.count)
                Text(t, k)
                    TALK TO THE HAND t
                    TALK TO THE HAND n + k
                None
                    TALK TO THE HAND 0
"""
    main.write_text(original)
    for path in (main, api):
        assert run(a, "fmt", path, "--stdout") == path.read_bytes()
    for old, new in [('layouts(1)', '"bad"'), ("box.count", "box.missing"),
                     ('        None\n            TAKE IT BACK ""\n', ''), ("Text(s, n)", "Text(s)")]:
        main.write_text(original.replace(old, new))
        assert run(a, "check", main, bad=True) == run(a, "emit-ir", main, bad=True)
    main.write_text(original)
    for action in ("ir", "ir-opt", "emit-ir", "emit-c"):
        data = run(a, action, main)
        assert data == run(a, action, main)
        if action.startswith("ir"):
            assert b"lib.Box" in data and b"lib.Message" in data
            continue
        c = root / "out.c"
        c.write_bytes(data)
        run("cc", "-std=c17", "-DARNIE_ARC_STATS", c, "-o", root / "run")
        assert run(root / "run") == b"1\n2\nab\nAFFIRMATIVE\nab\n3\n"

    main.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE types = {"kind E": "enum", "names E": " A B", "member E A": "", "member E B": " int", "kind R": "record", "names R": " x y", "member R x": " int", "member R y": " int"}
    STAY HERE entry = label(0)
    STAY HERE owner = instruction("param", "m", "", " E")
    STAY HERE a = Instruction(op = "case", name = "A", pop = " E", push = "", yes = 1, no = 1, site = "m")
    STAY HERE b = Instruction(op = "case", name = "B", pop = " E", push = " int", yes = 2, no = 2, site = "m")
    STAY HERE dup = Instruction(op = "case", name = "A", pop = " E", push = "", yes = 2, no = 2, site = "m")
    STAY HERE drop = instruction("release", "m", " E", "")
    STAY HERE done = instruction("return", "void", "", "")
    TALK TO THE HAND verifiedTypes([entry, owner, a, b, label(1), drop, done, label(2), instruction("discard", "", " int", ""), drop, done], "", " E", types)
    TALK TO THE HAND verifiedTypes([entry, owner, a, label(1), drop, done], "", " E", types)
    TALK TO THE HAND verifiedTypes([entry, owner, a, dup, label(1), drop, done, label(2), drop, done], "", " E", types)
    TALK TO THE HAND validShape(instruction("variant", "B", " bool", " E"), "", types)
    TALK TO THE HAND validShape(instruction("record", " x x", " int int", " R"), "", types)
    TALK TO THE HAND validShape(instruction("field", "y", " R", " string"), "", types)
    TALK TO THE HAND validShape(instruction("call", "missing", "", " E"), "", types)
""")
    assert run(a, "run", main) == b"AFFIRMATIVE\n" + b"NEGATIVE\n" * 6

    # The private checker does not validate layout cycles or uniqueness.
    for decl in ["WHAT'S IN THIS Box\n    child: Box\n",
                 "WHAT'S IN THIS Box\n    n: int\n" * 2,
                 "WHAT THE HELL ARE YOU Status\n    Ok\n" * 2]:
        main.write_text(decl + "\nIT'S SHOWTIME\n    TALK TO THE HAND 42\n")
        p = subprocess.run([a, "driver-ir", main], capture_output=True, timeout=3)
        assert p.returncode == 1 and not p.stdout and b"unsupported" in p.stderr, p
