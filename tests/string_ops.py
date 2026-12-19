"""Native text operations against exact Python string results."""
import subprocess
import sys
import tempfile
from pathlib import Path


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "text.arn"
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    TALK TO THE HAND string . replace ( MARK("abab"), MARK("ab"), MARK("X") )
    TALK TO THE HAND string.join([], ",")
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND string.trim(S)
"""
    cases = ["", "  ", " aaaa ", "éAé🦋", "A\0a\0", "\t\u00a0ababa\t"]
    expected = {s: ["abab", "ab", "X", "XX", "", s.strip(" \t\r\n\v\f")] for s in cases}
    for i, sep in enumerate(["", "aa", "aba", "é", "A", "\0"]):
        literal = f'"{sep}"' if sep else '""'
        if sep == "\0":
            literal = 'ZERO'
            source += """            STAY HERE ZERO = string.decode(bytes.fromInt(0))
            WHAT IF THIS IS A DREAM ZERO != NO CHANCE
"""
        indent = " " * (16 if sep == "\0" else 12)
        for line in [
            f'STAY HERE POS{i} = string.search(S, {literal})',
            f'WHAT IF THIS IS A DREAM POS{i} != NO CHANCE',
            f'    TALK TO THE HAND POS{i}',
            'I GUESS NOT',
            '    TALK TO THE HAND -1',
            f'STAY HERE PARTS{i} = string.split(S, {literal})',
            f'TALK TO THE HAND list.length(PARTS{i})',
            f'TALK TO THE HAND string.join(PARTS{i}, "|")',
            f'TALK TO THE HAND string.replace(S, {literal}, "aa")',
        ]:
            source += indent + line + "\n"
        for s in cases:
            parts = s.split(sep) if sep else list(s)
            expected[s].extend([str(s.find(sep)), str(len(parts)), "|".join(parts), s.replace(sep, "aa")])
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    for s in cases:
        path.with_name("input").write_text(s)
        p = subprocess.run([exe], cwd=d, capture_output=True, check=True, text=True)
        assert " live=0 live_bytes=0 " in p.stderr and p.stderr.count("\n") == 1, p.stderr
        assert p.stdout == "\n".join(expected[s]) + "\n", p
    for call, error in [('join([1], "")', 'E010'), ('trim(1)', 'E010'),
                        ('replace("", "", 1)', 'E010'), ('search("", 1)', 'E010'),
                        ('split("", "")', None), ('split("")', 'E021'),
                        ('trim("", "")', 'E021'), ('trim', 'E004')]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = string." + call + "\n", error)
