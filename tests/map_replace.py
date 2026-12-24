"""Check native map replacement under collisions, sharing and ARC."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
# a and i share their initial bucket. Read the old value into the replacement
# and keep a loop snapshot alive across a write to its second entry.
program = """WHAT'S IN THIS ROW
    WORD: string

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "!")

LEARN IT WELL EDIT(M: {string: ROW}) {string: ROW}
    TAKE IT BACK map.put(M, "a", ROW(WORD = "new"))

IT'S SHOWTIME
    LIQUID METAL M = {"a": ROW(WORD = "first"), "i": ROW(WORD = string.concat("tw", "o"))}
    STAY HERE FOUND = M["i"]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        M = map.put(M, "i", FOUND)
    M = map.put(M, "i", ROW(WORD = MARK("value")))
    STAY HERE OTHER = EDIT(M)
    REPEAT K, V in OTHER
        TALK TO THE HAND "{K} {V.WORD}"
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V.WORD}"
        M = map.put(M, "i", ROW(WORD = "after"))
    STAY HERE OLD = M
    M = map.put(M, "", ROW(WORD = "empty"))
    M = map.put(M, MARK(""), ROW(WORD = MARK("last")))
    M = map.put(M, MARK(""), ROW(WORD = MARK("again")))
    TALK TO THE HAND map.length(OLD)
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V.WORD}"
"""
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    exe = path.with_suffix("")

    def run(source):
        path.write_text(source)
        path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        c = subprocess.check_output([compiler, "emit-c", path])
        subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-x", "c", "-", "-o", exe], input=c, check=True)
        p = subprocess.run([exe], capture_output=True, text=True, check=True)
        assert " live=0 live_bytes=0 " in p.stderr, p
        return p.stdout.splitlines()

    assert run(program) == ["value", "a new", "i value!", "a first", "i value!",
                            "", "last", "", "again", "2", "a first", "i after",
                            " empty", "! again!"]
    for args, diagnostic in [('M, 1, 2', 'E010: expected string'),
                             ('M, "", "x"', 'E010: wrong map value type'),
                             ('M, ""', 'E021: expected value after map key')]:
        path.write_text(f"""IT'S SHOWTIME
    LIQUID METAL M = {{"": 1}}
    M = map.put({args})
""")
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p

    # The original must survive both a different destination and a nested put
    # whose surrounding expression still reads M.
    assert run("""DO IT LEARN IT WELL KEEP(A: {string: int}, B: {string: int}) {string: int}
    TALK TO THE HAND map.length(A)
    TAKE IT BACK B

IT'S SHOWTIME
    LIQUID METAL M = {"": 1}
    STAY HERE COPY = map.put(M, "", 2)
    M = KEEP(map.put(M, "", 3), M)
    STAY HERE OLD = M
    M = map.put(M, "", 4)
    REPEAT V in COPY
        TALK TO THE HAND V
    REPEAT V in OLD
        TALK TO THE HAND V
    REPEAT V in M
        TALK TO THE HAND V
""") == ["1", "2", "1", "4"]
