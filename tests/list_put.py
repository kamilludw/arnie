"""Check native immutable replacement, fault spans, retained items and copy costs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """WHAT'S IN THIS CARD
    LABEL: string

WHAT THE HELL ARE YOU TOKEN
    WORD(string)

LEARN IT WELL FIRST(XS: [int]) [int]
    TAKE IT BACK list.put(XS, 0, 9)

DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    LIQUID METAL XS = [1, 2, 3]
    STAY HERE YS = FIRST(XS)
    STAY HERE OLD = XS
    XS = list.put(XS, 2, XS[0])
    TALK TO THE HAND OLD[2]
    TALK TO THE HAND YS[0]
    TALK TO THE HAND list.length(XS)
    REPEAT N in XS
        TALK TO THE HAND N
        XS = list.put(XS, 1, 8)
    TALK TO THE HAND XS[1]
    TALK TO THE HAND list.put([TRACE(4)], TRACE(0), TRACE(7))[0]
    LIQUID METAL CARDS = [CARD(LABEL = string.concat("a","b")), CARD(LABEL = "c")]
    CARDS = list.put(CARDS, 0, CARDS[0])
    CARDS = list.put(CARDS, 1, CARDS[0])
    CARDS = list.put(CARDS, 0, CARD(LABEL = string.concat("d", "e")))
    STAY HERE COPY = list.put(CARDS, 0, CARDS[1])
    TALK TO THE HAND COPY[0].LABEL
    TALK TO THE HAND CARDS[0].LABEL
    LIQUID METAL WORDS = [TOKEN.WORD(string.concat("f", "g"))]
    WORDS = list.put(WORDS, 0, WORDS[0])
    HOW DO I LOOK WORDS[0]
        WORD(S)
            TALK TO THE HAND S
    LIQUID METAL DATA = [bytes.encode("hi")]
    DATA = list.put(DATA, 0, DATA[0])
    TALK TO THE HAND bytes.length(DATA[0])
"""
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "put.arn"
    exe = path.with_suffix("")

    def generated(source, *flags):
        path.write_text(source)
        path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        c = subprocess.check_output([compiler, "emit-c", path])
        subprocess.run(["cc", "-std=c17", "-O2", *flags, "-x", "c", "-", "-o", exe],
                       input=c, check=True)
        return subprocess.run([exe], capture_output=True, text=True, check=True)

    result = generated(program, "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                       "-fno-sanitize-recover=all")
    assert result.stdout == "3\n9\n3\n1\n2\n1\n8\n4\n0\n7\n7\nab\nde\nfg\n2\n", result
    assert " live=0 live_bytes=0 " in result.stderr, result
    for args, error in [
        ("1, 0, 2", "E010: expected a list"),
        ("[1], NEGATIVE, 2", "E010: expected int"),
        ('[1], 0, "x"', "E010: wrong element type"),
        ("[1], 0", "E021: expected element"),
        ("[1], 0, 2, 3", "E021: expected ')'"),
        ("[1], MISSING, 2", "E007: unknown local"),
        ("[], 0, 1", "E010: empty list requires a list type"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = list.put({args})\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and error in bad.stderr, (args, bad)

    cases = [("[7]", -1), ("[7]", 1), ("[7]", 2**63-1), ("[7]", -2**63), ("[]", 0)]
    path.write_text("".join(f"""COME OVER AND FIND OUT "range {i}"
    STAY HERE XS: [int] = {xs}
    STAY HERE _ = list.put(XS, {index}, 3)

""" for i, (xs, index) in enumerate(cases)))
    bad = subprocess.run([compiler, "test", path, "--json"], capture_output=True)
    assert bad.returncode == 1 and not bad.stderr, bad
    results = json.loads(bad.stdout)["tests"]
    assert len(results) == len(cases)
    for result, (_, index) in zip(results, cases):
        assert not result["passed"] and result["message"] == "list range out of bounds", result
        call = path.read_bytes()[result["start"]:result["end"]]
        assert call == f"list.put(XS, {index}, 3)".encode(), result

    path.write_text("""DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE _ = list.put([TRACE(1)], TRACE(-1), TRACE(3))
""")
    bad = subprocess.run([compiler, "run", path], capture_output=True, text=True)
    assert (bad.returncode, bad.stdout, bad.stderr) == (1, "1\n-1\n3\n", "line 6: list range out of bounds\n"), bad

    # An existing method on a legacy receiver named list still wins.
    path.write_text("""TRUST ME Reader
    LEARN IT WELL put(n: int) int

WHAT'S IN THIS Meter
    value: int

YOU ARE JOHN CONNOR Reader for Meter
    LEARN IT WELL put(n: int) int
        TAKE IT BACK self.value + n

LEARN IT WELL checked(list: Meter?) int
    WHAT IF THIS IS A DREAM list != NO CHANCE
        TAKE IT BACK list.put(3)
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE list = Meter(value = 40)
    TALK TO THE HAND checked(list)
    TALK TO THE HAND list.put(2)
""")
    assert subprocess.check_output([compiler, "--legacy-names", "run", path]) == b"43\n42\n"

    for shared in (False, True):
        retain = "        STAY HERE OLD = XS\n" if shared else ""
        check = "        TALK TO THE HAND OLD[I]\n" if shared else ""
        result = generated(f"""IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 1024
        XS = list.append(XS, list.length(XS))
    LIQUID METAL I = 0
    REPEAT I < 1024
{retain}        XS = list.put(XS, I, -I)
{check}        I += 1
    REPEAT X in XS
        TALK TO THE HAND X
""", "-DARNIE_LIST_STATS")
        expected = list(range(1024)) if shared else []
        expected.extend(-i for i in range(1024))
        assert list(map(int, result.stdout.split())) == expected
        copies = 1024 if shared else 0
        assert result.stderr == f"LIST copied_bytes={8192*copies} capacity_changes={11+copies}\n", result.stderr
