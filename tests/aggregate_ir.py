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

DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

LEARN IT WELL read(m: lib.Message) string
    HOW DO I LOOK m
        Text(s, _)
            TAKE IT BACK s
        None
            TAKE IT BACK ""

IT'S SHOWTIME
    LIQUID METAL box = lib.Box(note = lib.Message.Text(string.concat("a", "b"), mark(1)), count = mark(2))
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
    for old, new in [('mark(1)', '"bad"'), ("box.count", "box.missing"),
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
