"""Verify visible snapshots and count copied prefixes in emitted native C."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def invoke(command, *args, status=0):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    assert p.returncode == status and (not p.stderr or status), p
    return p


def execute(program, expected):
    source.write_text(program)
    source.write_bytes(invoke("fmt", "--stdout").stdout)
    invoke("fmt", "--check")
    code = invoke("emit-c").stdout
    assert code == invoke("emit-c").stdout
    # Table growth statistics exclude same-capacity copies. Count the actual
    # number of entries retained in map_copy for maps and sets separately.
    site = b"size_t count = (size_t)m.length - (skip != 0);"
    if b"map_copy(" in code:
        assert code.count(site) == 1
        code = code.replace(site, site + b' fprintf(stderr,"rows=%zu\\n",count);')
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, check=True)
    p = subprocess.run([exe], capture_output=True, text=True)
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    rows = sum(map(int, re.findall(r"rows=(\d+)\n", p.stderr)))
    stats = re.fullmatch(r"(?:rows=\d+\n)*(?:LIST copied_bytes=(\d+) capacity_changes=\d+\n)?"
                         r"ARC allocations=\d+ live=0 live_bytes=0 retains=\d+ releases=\d+\n", p.stderr)
    assert stats, p
    return int(stats[1] or 0), rows


trace = """DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

"""
semantics = trace + """IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("o", "ld"), "end"]
    XS = list.put(list.put(XS, TRACE(0), "new"), TRACE(1), "was {XS[0]}")
    TALK TO THE HAND XS[1]
    STAY HERE OLD = XS
    XS = list.append(list.put(XS, 0, XS[1]), OLD[0])
    TALK TO THE HAND OLD[0]
    TALK TO THE HAND XS[2]
    LIQUID METAL M: {int: string} = {}
    M = map.put(map.put(M, TRACE(2), "a"), TRACE(3), "size {map.length(M)}")
    STAY HERE BEFORE = M
    M = map.put(map.put(M, 2, "b"), 3, string.concat("y", "z"))
    REPEAT V in BEFORE
        TALK TO THE HAND V
    REPEAT V in M
        TALK TO THE HAND V
    LIQUID METAL S = {"x"}
    STAY HERE SAVED = S
    S = set.add(set.add(set.add(S, "x"), "y"), "{set.length(S)}")
    TALK TO THE HAND set.length(SAVED)
    REPEAT V in S
        TALK TO THE HAND V
    LIQUID METAL Q = priority.push(priority.new(1), 42, 0)
    STAY HERE FULL = Q
    Q = priority.push(priority.pop(priority.push(Q, 1, -1)), Q[2] + 1, 1)
    TALK TO THE HAND FULL[2]
    TALK TO THE HAND Q[2]
    TALK TO THE HAND priority.length(priority.pop(priority.pop(Q)))
    TALK TO THE HAND priority.length(priority.pop(priority.push([], 1, 1)))
    LIQUID METAL UNIQUE = priority.push(priority.new(2), 9, 5)
    UNIQUE = priority.push(priority.pop(UNIQUE), priority.length(UNIQUE), 0)
    TALK TO THE HAND UNIQUE[2]
    LIQUID METAL NS: [int] = []
    NS = list.append(list.append(NS, 3), list.length(NS))
    TALK TO THE HAND NS[1]
    LIQUID METAL WORDS = [string.concat("o", "ld")]
    WORDS = list.put(list.put(WORDS, 0, "new"), 0, WORDS[0])
    TALK TO THE HAND WORDS[0]
    STAY HERE AGAIN = list.put(list.put(WORDS, 0, "different"), 0, "last")
    TALK TO THE HAND WORDS[0]
    TALK TO THE HAND AGAIN[0]
"""

work = {
    "append": ("XS: [int] = []", "XS = list.append(list.append(XS, 1), 2)", "list.length(XS)", "64"),
    "put": ("XS = list.fill(8, 0)", "XS = list.put(list.put(XS, 0, I), 7, I)", "XS[0] + XS[7]", "62"),
    "map": ("M: {int: int} = {}", "M = map.put(map.put(M, I, 1), I, 2)", "map.length(M)", "32"),
    "set": ("S: {int} = {}", "S = set.add(set.add(S, I), I + 32)", "set.length(S)", "64"),
    "heap": ("Q = priority.push(priority.new(2), 0, 0)",
             "Q = priority.push(priority.pop(Q), I, I)", "Q[2]", "31"),
}

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "nested.arn"
    source.write_text("""IT'S SHOWTIME
    LIQUID METAL MAYBE: int? = 9
    MAYBE = NO CHANCE
    TALK TO THE HAND MAYBE == NO CHANCE
""")
    invoke("check")
    assert invoke("run").stdout == b"AFFIRMATIVE\n"
    execute(semantics, ["0", "1", "was old", "new", "new", "2", "3", "a", "size 0",
                        "b", "yz", "1", "x", "y", "1", "42", "43", "0", "-1",
                        "1", "0", "old", "old", "last"])
    for expression, error in [("list.put(list.append([1], 2), 1)", "E021"),
                              ("set.add(set.add({1}, 2), NEGATIVE)", "E010"),
                              ("list.append(list.append([1], 2), MISSING)", "E007")]:
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expression}\n")
        assert error.encode() in invoke("check", status=1).stderr
    for inner, outer in [(-1, 0), (0, 1)]:
        first = f"list.put([1], {inner}, 2)"
        second = f"list.put({first}, {outer}, 3)"
        source.write_text(f'COME OVER AND FIND OUT "bounds"\n    STAY HERE _ = {second}\n')
        result, = json.loads(invoke("test", "--json", status=1).stdout)["tests"]
        assert not result["passed"] and result["message"] == "list range out of bounds", result
        assert source.read_text()[result["start"]:result["end"]] == (first if inner else second)
    source.write_text(trace + """IT'S SHOWTIME
    STAY HERE _ = list.put(list.put([1], TRACE(-1), TRACE(2)), TRACE(3), TRACE(4))
""")
    bad = invoke("run", status=1)
    assert (bad.stdout, bad.stderr) == (b"-1\n2\n", b"line 6: list range out of bounds\n"), bad
    costs = {}
    for name, (initial, update, check, answer) in work.items():
        costs[name] = execute(f"""IT'S SHOWTIME
    LIQUID METAL {initial}
    LIQUID METAL I = 0
    REPEAT I < 32
        {update}
        I += 1
    TALK TO THE HAND {check}
""", [answer])
    print("Copied list bytes and table entries", costs)
    assert costs == {"append": (0, 0), "put": (0, 0), "map": (0, 0),
                     "set": (0, 0), "heap": (16, 0)}
    # An exit in the last item must unwind just the latest owner.
    assert execute("""DO IT LEARN IT WELL STOP() string
    TALK TO THE HAND "stopped"
    HASTA LA VISTA, BABY 0

IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "b")]
    XS = list.append(list.append(list.put(XS, 0, XS[0]), string.concat("c", "d")), STOP())
    TALK TO THE HAND XS[0]
""", ["stopped"]) == (0, 0)
