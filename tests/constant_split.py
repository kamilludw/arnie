"""Literal fields, task isolation and dynamic argument evaluation on both C paths."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, error=False, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == int(error), p
    if error:
        assert not p.stdout, p
        return p.stderr
    assert not p.stderr, p
    return p.stdout


program = r'''LEARN IT WELL ROUTE() [string]
    TAKE IT BACK string.split("north::south", ":")

LEARN IT WELL CHECK(NAME: string) bool
    LIQUID METAL XS = ROUTE()
    STAY HERE SNAP = XS
    STAY HERE MORE = list.append(XS, XS[0])
    XS = list.put(XS, 1, NAME)
    LIQUID METAL YS = ROUTE()
    YS = list.append(YS, YS[2])
    TAKE IT BACK XS == ["north", NAME, "south"] && SNAP == ["north", "", "south"] && MORE == ["north", "", "south", "north"] && YS == ["north", "", "south", "south"] && ROUTE() == SNAP

DO IT LEARN IT WELL MARK(N: int, S: string) string
    TALK TO THE HAND N
    TAKE IT BACK S

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE A = CHECK("east")
        STAY HERE B = CHECK("west")
    TALK TO THE HAND A && B
    TALK TO THE HAND string.join(ROUTE(), "|")
    TALK TO THE HAND string.join(string.split(MARK(1, "A:B"), MARK(2, ":")), "|")
    LIQUID METAL SEP = ":"
    REPEAT I in [1, 2]
        TALK TO THE HAND string.join(string.split("a:b", SEP), "|")
        TALK TO THE HAND string.join(string.split("x{I}y", "1"), "|")
        TALK TO THE HAND string.join(string.split("x1y", "{I}"), "|")
        SEP = "b"
'''
expected = ["AFFIRMATIVE", "north||south", "1", "2", "A|B", "a|b", "x|y", "x|y", "a:|", "x2y", "x1y"]
cases = [
    ("", ""), ("", ":"), (":", ":"), ("aaaaa", "aa"), ("a", "ab"),
    ("💡東京💡💡", "💡"), ("éé\0🍐", ""), ("a\0x\0\0x", "\0x"),
    ('\n"\\{}\t\r', '"'), ("猫" * 80 + "a", "猫" * 15 + "a"),
    ("a" * 4096, "a"), ("a" * 49 + "b", "a" * 16 + "b"),
]


def literal(s):
    return json.dumps(s, ensure_ascii=False).replace(r"\u0000", r"\0").replace("{", r"\{").replace("}", r"\}")


program += "    REPEAT PASS in [1, 2]\n        TALK TO THE HAND PASS\n"
fields = []
for text, sep in cases:
    parts = text.split(sep) if sep else list(text)
    program += f'        TALK TO THE HAND string.join(string.split(({literal(text)}), {literal(sep)}), "|")\n'
    fields.append("|".join(parts))
expected += ["1", *fields, "2", *fields]

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.arn"
    exe = source.with_suffix("")
    source.write_text(program)
    formatted = run(compiler, "fmt", source, "--stdout")
    source.write_bytes(formatted)
    run(compiler, "fmt", source, "--check")
    assert run(compiler, "fmt", source, "--stdout") == formatted
    code = run(compiler, "emit-c", source)
    assert code == run(compiler, "emit-c", source)
    assert all(call in code for call in (b" = list_append(", b" = list_put(", b" = list_push("))
    for threaded in [True, False]:
        flags = [] if threaded else ["-DARNIE_ARC_STATS"]
        run("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe, input=code)
        p = subprocess.run([exe], env=dict(os.environ, ARNIE_TASK_TRACE="1"),
                           timeout=30, capture_output=True)
        assert p.returncode == 0 and p.stdout == ("\n".join(expected) + "\n").encode(), p
        mode = b"thread" if threaded else b"inline"
        assert p.stderr.count(b" call " + mode + b"\n") == 2, p.stderr
        if not threaded:
            assert b" live=0 live_bytes=0 " in p.stderr, p.stderr

    for expression, error in [('string.split("a")', "E021"), ('string.split("a", 1)', "E010"),
                              (r'string.split("\z", "")', "E006"), ('string.split(X, "")', "E007")]:
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expression}\n")
        diagnostic = run(compiler, "check", source, error=True)
        assert run(compiler, "emit-c", source, error=True) == diagnostic
        info = json.loads(run(compiler, "check", source, "--json", error=True))
        assert info["code"] == error and info["line"] == 2, info
    source.write_text('''DO IT LEARN IT WELL MARK() string
    TALK TO THE HAND "!"
    TAKE IT BACK ":"

LEARN IT WELL BAD() [string]
    TAKE IT BACK string.split("a:b", MARK())

IT'S SHOWTIME
    TALK TO THE HAND list.length(BAD())
''')
    assert b"E018" in run(compiler, "emit-c", source, error=True)
    calls = code.count(b" = text_split(")
    assert calls == 4, f"expected only four dynamic splits, got {calls}"

    # A one-shot entry call has no repeat work to save. Preserve runtime
    # allocation accounting and avoid inflating the executable for it.
    source.write_text("""IT'S SHOWTIME
    TALK TO THE HAND string.join(string.split("é🦋", ""), "-")
""")
    assert run(compiler, "emit-c", source).count(b" = text_split(") == 1
