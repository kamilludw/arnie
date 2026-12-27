"""Native fallback dispatch, flow facts, ownership and diagnostic boundaries."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


enum = """WHAT THE HELL ARE YOU EVENT
    I
    TEXT(string, int)
    LOST(bytes)

"""
program = enum + """DO IT LEARN IT WELL LOAD(N: int) EVENT
    TALK TO THE HAND N
    WHAT IF THIS IS A DREAM N == 1
        TAKE IT BACK EVENT.I
    WHAT IF THIS IS A DREAM N == 2
        TAKE IT BACK EVENT.LOST(bytes.encode("lost"))
    TAKE IT BACK EVENT.TEXT(string.concat("o", "k"), N)

LEARN IT WELL READ(E: EVENT) string
    HOW DO I LOOK E
        TEXT(S:string,_)
            TAKE IT BACK S
        I GUESS NOT
            TAKE IT BACK "other"

IT'S SHOWTIME
    REPEAT N in [1, 2, 3, 4]
        HOW DO I LOOK LOAD(N)
            I
                GO ON
            I GUESS NOT
                HOW DO I LOOK LOAD(N)
                    LOST(_)
                        TALK TO THE HAND "lost"
                    I GUESS NOT
                        TALK TO THE HAND READ(LOAD(N))
                        ABORT MISSION
    TALK TO THE HAND READ(LOAD(1))
"""

prefix = enum + """LEARN IT WELL READ(E: EVENT) int
    HOW DO I LOOK E
"""
unit = """        I
            TAKE IT BACK 1
"""
named = """        TEXT(_, N)
            TAKE IT BACK N
"""
lost = """        LOST(_)
            TAKE IT BACK 2
"""
fallback = """        I GUESS NOT
            TAKE IT BACK 0
"""
entry = """
IT'S SHOWTIME
    TALK TO THE HAND READ(EVENT.I)
"""

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "main.arn"
    source.write_text(program)
    formatted = invoke("fmt", "--stdout")
    assert b"TEXT(S: string, _)" in formatted and formatted.count(b"I GUESS NOT") == 3
    source.write_bytes(formatted)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == formatted
    stats = json.loads(invoke("check", "--stats"))
    assert (stats["match_dispatches"], stats["match_branches"]) == (3, 6)
    code = invoke("emit-c")
    assert invoke("emit-c") == code and code.count(b"default: abort();") >= 3
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == b"1\n2\n2\nlost\n3\n3\n3\nok\n1\nother\n", p
    assert b" live=0 live_bytes=0 " in p.stderr, p

    for arms, error in [
        (unit + unit + fallback, "E009: duplicate match arm"),
        (unit + named, "E024: missing match arm"),
        (fallback + unit, "E024: expected a named arm before fallback"),
        (fallback, "E024: expected a named arm before fallback"),
        (unit + fallback + lost, "E024: fallback must be last"),
        (unit + fallback * 2, "E024: fallback must be last"),
        (unit + named + lost + fallback, "E024: redundant fallback"),
        (unit + fallback.replace("NOT", "NOT(_)"), "E003"),
        (unit + "        I GUESS NOT\n", "E002"),
        (unit.replace("        I", "        UNKNOWN") + fallback, "E024: unknown variant"),
        (named.replace("_, N", "N") + fallback, "E024: wrong binding count"),
        (named.replace("_, N", "_, N: bool") + fallback, "E010: payload type mismatch"),
        (named.replace("_, N", "_, bad") + fallback, "E004"),
        (named + fallback.replace("BACK 0", "BACK N"), "E007"),
        (named + fallback.replace("BACK 0", "BACK AFFIRMATIVE"), "E022: return type does not match function signature"),
        (named + fallback.replace("TAKE IT BACK 0", "TALK TO THE HAND 0"), "E018"),
        (named + fallback + "    TAKE IT BACK 1\n", "E015"),
    ]:
        source.write_text(prefix + arms + entry)
        invoke("check", error=error)

    for expr in ["1", "AFFIRMATIVE", '"text"', "[E]"]:
        source.write_text(prefix.replace("LOOK E", "LOOK " + expr) + unit + fallback + entry)
        invoke("check", error="E010: expected an enum")

    source.write_text(prefix + named + fallback + """
COME OVER AND FIND OUT "fallback"
    NO FEAR READ(EVENT.I) == 0
""")
    coverage = json.loads(invoke("test", "--coverage"))["coverage"]
    arms = [point for point in coverage["points"] if point["kind"] == "arm"]
    data = source.read_bytes()
    assert [(data[p["start"]:p["end"]], p["hit"]) for p in arms] == [
        (b"TEXT", False), (b"I GUESS NOT", True)]

    # One continuing path leaves the error unexamined.
    source.write_text(enum + """LEARN IT WELL CHECK(E: EVENT) int
    STAY HERE _, ERR = ioMatch("a", "a")
    HOW DO I LOOK E
        I
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TAKE IT BACK 1
        I GUESS NOT
            STAY HERE _ = 0
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND CHECK(EVENT.I)
""")
    invoke("check", error="E020")

    # A pending success value remains guarded even inside a fallback.
    source.write_text(source.read_text().replace("_, ERR", "OK, ERR")
                      .replace("STAY HERE _ = 0", "STAY HERE _ = OK"))
    invoke("check", error="check that the error is NO CHANCE")

    # An optional Timeout arm alone cannot justify a fallback in a plain program.
    plain = """LEARN IT WELL CODE(E: IoError) int
    HOW DO I LOOK E
""" + "".join(f"        {name}\n            TAKE IT BACK 1\n"
              for name in ("Argument", "Encoding", "Path", "Open", "Read", "Write")) + fallback
    source.write_text(plain + """
IT'S SHOWTIME
    TALK TO THE HAND CODE(IoError.Read)
""")
    invoke("check", error="E024: redundant fallback")
    source.write_text("""LEARN IT WELL CODE(E: IoError) int
    HOW DO I LOOK E
        Timeout
            TAKE IT BACK 1
""" + fallback + """
IT'S SHOWTIME
    TALK TO THE HAND CODE(IoError.Read)
""")
    assert invoke("run") == b"0\n"
    source.write_text(plain + """
IT'S SHOWTIME
    STAY HERE _, _, _, ERR = ioRunTimed(["/bin/true"], [], 0, 0)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND CODE(ERR)
""")
    assert invoke("run") == b"0\n"

    if Path(sys.argv[1]).name == "arnie":
        source.write_text(prefix + unit + fallback + entry)
        invoke("check")
        for command in ("ir", "ir-opt", "emit-ir"):
            invoke(command, error="unsupported IR body")
