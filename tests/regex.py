"""Capture, syntax, resource limits and bounded nonmatch cases."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

LEARN IT WELL FIND(S: string, P: string) [int]
    TAKE IT BACK string . regex ( S, P )

IT'S SHOWTIME
    STAY HERE A = FIND(MARK("aaab"), MARK("^(a*)(a?)b$"))
    REPEAT I in A
        TALK TO THE HAND I
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND list.length(FIND(S, "a*a*a*a*a*a*a*a*b"))
            TALK TO THE HAND list.length(FIND(S, "^.$"))
"""
    expected = ["aaab", "^(a*)(a?)b$", "0", "4", "0", "3", "3", "3", "0", "0"]
    cases = [
        ("", "", [0, 0]), ("", "^()$", [0]*4), ("a", "$", [1, 1]),
        ("ba", "^a", []), ("ba", "a$", [1, 2]), ("a", "a+a", []),
        ("aaa", "(a+)(a+)", [0, 3, 0, 2, 2, 3]),
        ("é🦋", ".(.)", [0, 2, 1, 2]), ("a\nb", "a.b", [0, 3]),
        ("a.", r"\.", [1, 2]), ("aab", "a?ab", [0, 3]),
        ("é"*128, "é"*128, [0, 128]), ("", "a"*129, [-2]),
        ("", "()"*8, [0]*18), ("", "()"*9, [-3]),
    ]
    cases += [("a", p, [-1]) for p in [
        "(", ")", "(a)+", "a|b", "[a]", "a{2}", "a**", "*", "a+?",
        "(?=a)", r"(a)\1", r"\d", "\\", "^*", "$?", "a^", "$a",
    ]]
    for i, (s, p, offsets) in enumerate(cases):
        a, b = (json.dumps(x, ensure_ascii=False) for x in (s, p))
        b = b.replace("{", r"\{").replace("}", r"\}")
        source += f"""    STAY HERE M{i} = FIND({a}, {b})
    TALK TO THE HAND list.length(M{i})
    REPEAT X in M{i}
        TALK TO THE HAND X
"""
        expected.extend(map(str, [len(offsets), *offsets]))
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    for data in [b"a"*100000, b"\0"]:
        (path.parent / "input").write_bytes(data)
        expected[9] = str(2 if len(data) == 1 else 0)
        p = subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=10)
        assert p.returncode == 0 and p.stdout.splitlines() == expected, p
        assert "live=0 live_bytes=0 " in p.stderr, p
    for args, code in [('1, ""', "E010"), ('"", 1', "E010"), ('""', "E021"),
                       ('"", "", ""', "E021")]:
        invoke(["check"], f"""IT'S SHOWTIME
    TALK TO THE HAND list.length(string.regex({args}))
""", code)
