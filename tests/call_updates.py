"""Native collection ownership and copy counts for updates through calls."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def run(*args):
    p = subprocess.run(args, capture_output=True, timeout=60)
    assert not p.returncode and not p.stderr, p
    return p.stdout


def exercise(compiler, path, program, expected, sanitize=True, preserved=None):
    path.write_text(program)
    path.write_bytes(run(compiler, "fmt", path, "--stdout"))
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    assert code and code == run(compiler, "emit-c", path)
    # Count copied value slots, excluding new writes, key pointers and buckets.
    probe = code
    if b"static Map map_copy(" in code:
        marker = b"size_t prefix = skip ? skip-1 : count;"
        assert code.count(marker) == 1
        probe = b"static unsigned long long copied, kept;\n#define main entry\n" + code.replace(
            marker, marker + b" copied += count*width;") + b"""
#undef main
int main(void) {
    int status = entry();
    fprintf(stderr, "MAP copied_bytes=%llu\\n", copied);
    fprintf(stderr, "MAP preserved_bytes=%llu\\n", kept);
    return status;
}
"""
        marker = b"s->items = realloc(s->items,"
        probe = probe.replace(marker, b"kept += s->used*s->width; " + marker)
    unit = path.with_suffix(".c")
    unit.write_bytes(probe)
    exe = path.with_suffix("")
    flags = ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"] if sanitize else []
    run("cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS", *flags, unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=60)
    assert p.returncode == 0 and p.stdout == expected, p
    assert b" live=0 live_bytes=0 " in p.stderr, p
    counts = re.findall(rb"^(?:LIST|MAP) copied_bytes=(\d+)", p.stderr, re.M)
    assert counts, p
    if preserved is not None:
        assert re.findall(rb"^MAP preserved_bytes=(\d+)", p.stderr, re.M) == [str(preserved).encode()], p
    return code, sum(map(int, counts))


def workload(kind, n):
    header = ""
    if kind == "record":
        header = "WHAT'S IN THIS BAG\n    ITEMS: [int]\n\n"
        t, seed, update = "BAG", "BAG(ITEMS = [])", "BAG(ITEMS = list.append(A.ITEMS, I))"
        values = "XS.ITEMS"
    elif kind == "list":
        t, seed, update, values = "[int]", "[]", "list.append(A, I)", "XS"
    else:
        t, seed, values = "{string: int}", "{}", "XS"
        update = 'map.put(A, "{I}", I)' if kind == "map" else (
            'map.put(A, "{I % ' + str(n) + '}", I)')
    replace = ""
    if kind == "replace":
        replace = f"""    REPEAT I < {2*n}
        XS = ADD(XS, I)
        I += 1
"""
    length = "map.length" if kind in ("map", "replace") else "list.length"
    total = n*(n-1)//2 + (n*n if replace else 0)
    return header + f"""LEARN IT WELL ADD(A: {t}, I: int) {t}
    TAKE IT BACK {update}

IT'S SHOWTIME
    LIQUID METAL XS: {t} = {seed}
    LIQUID METAL I = 0
    REPEAT I < {n}
        XS = ADD(XS, I)
        I += 1
{replace}    LIQUID METAL SUM = 0
    REPEAT X in {values}
        SUM += X
    TALK TO THE HAND {length}({values})
    TALK TO THE HAND SUM
""", f"{n}\n{total}\n".encode()


def checks(compiler, path):
    exercise(compiler, path, """WHAT'S IN THIS BAG
    ITEMS: [string]
    LABEL: string

LEARN IT WELL EXTEND(B: BAG, S: string) BAG
    TAKE IT BACK BAG(ITEMS = list.append(B.ITEMS, S), LABEL = B.LABEL)

LEARN IT WELL BOTH(A: [string], B: [string]) [string]
    STAY HERE C = list.append(A, B[0])
    TAKE IT BACK list.append(C, B[1])

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "!")

LEARN IT WELL SET(M: {string: string}, K: string, S: string) {string: string}
    TAKE IT BACK map.put(M, K, S)

LEARN IT WELL KEEP(A: {string: string}, B: {string: string}) {string: string}
    STAY HERE C = map.put(A, "a", "discard")
    TAKE IT BACK map.put(B, "i", "{map.length(C)}")

IT'S SHOWTIME
    LIQUID METAL B = BAG(ITEMS = [MARK("one")], LABEL = MARK("bag"))
    B = EXTEND(B, B.ITEMS[0])
    STAY HERE OLD = B
    B = EXTEND(B, MARK("two"))
    TALK TO THE HAND OLD.LABEL
    TALK TO THE HAND list.length(OLD.ITEMS)
    LIQUID METAL XS = B.ITEMS
    XS = BOTH(XS, XS)
    REPEAT S in XS
        TALK TO THE HAND S
    LIQUID METAL M: {string: string} = {}
    M = SET(M, MARK("key"), MARK("value"))
    M = SET(M, "a", MARK("first"))
    M = KEEP(M, M)
    STAY HERE BEFORE = M
    M = SET(M, "a", MARK("second"))
    M = KEEP(SET(M, "a", "nested"), M)
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V}"
        M = SET(M, "i", "after")
    REPEAT V in BEFORE
        TALK TO THE HAND V
    REPEAT V in M
        TALK TO THE HAND V
""", b"one\nbag\ntwo\nbag!\n2\none!\none!\ntwo!\none!\none!\nkey\nvalue\nfirst\nsecond\n"
         b"key! value!\na second!\ni 3\nvalue!\nfirst!\n2\nvalue!\nsecond!\nafter\n")

    exercise(compiler, path, """DO IT LEARN IT WELL EXIT(XS: [string]) [string]
    TALK TO THE HAND XS[0]
    HASTA LA VISTA, BABY 0

IT'S SHOWTIME
    LIQUID METAL A = [string.concat("a", "b")]
    A = EXIT(A)
    TALK TO THE HAND "unreachable"
""", b"ab\n")

    exercise(compiler, path, """LEARN IT WELL DUPLICATE(XS: [string], S: string) [string]
    TAKE IT BACK list.append(XS, S)

LEARN IT WELL COPY(M: {string: string}) {string: string}
    STAY HERE OLD = M[""]
    WHAT IF THIS IS A DREAM OLD != NO CHANCE
        TAKE IT BACK map.put(M, "", OLD)
    TAKE IT BACK M

LEARN IT WELL INITIAL() [int]
    TAKE IT BACK [1, 2]

LEARN IT WELL PUSH(XS: [int]) [int]
    TAKE IT BACK list.append(XS, XS[0])

IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "b")]
    XS = DUPLICATE(XS, XS[0])
    TALK TO THE HAND XS[1]
    LIQUID METAL M = {"": string.concat("c", "d")}
    M = COPY(M)
    REPEAT S in M
        TALK TO THE HAND S
    LIQUID METAL INTS = INITIAL()
    INTS = PUSH(INTS)
    TALK TO THE HAND INTS[2]
    TALK TO THE HAND list.length(INITIAL())
""", b"ab\ncd\n1\n2\n")

    guarded = """LEARN IT WELL ADD(XS: [string], PATH: string) ([string], IoError?)
    STAY HERE NAME, ERR = ioRel("docs", PATH)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK XS, ERR
    TAKE IT BACK list.append(XS, NAME), NO CHANCE

LEARN IT WELL TRY(XS: [string], PATH: string) [string]
    STAY HERE NEXT, ERR = ADD(XS, PATH)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK XS
    TAKE IT BACK NEXT

IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "b")]
    XS = TRY(XS, "/tmp")
    TALK TO THE HAND list.length(XS)
    XS = TRY(XS, "docs/name")
    TALK TO THE HAND XS[0]
    TALK TO THE HAND XS[1]
"""
    exercise(compiler, path, guarded, b"1\nab\nname\n")
    for source, diagnostic in [
        (guarded.replace("TAKE IT BACK XS\n", "TAKE IT BACK NEXT\n"), b"E010: check that the error is NO CHANCE"),
        (guarded.replace('"/tmp"', '1'), b"E010"),
        (guarded.replace('"/tmp"', 'UNKNOWN'), b"E007"),
        (guarded.replace('XS, "/tmp"', 'XS'), b"E021"),
    ]:
        path.write_text(source)
        p = subprocess.run([compiler, "check", path], capture_output=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p

    counts = {}
    for kind in ("list", "record", "map", "replace"):
        kept = 992 if kind in ("map", "replace") else None
        _, counts[kind] = exercise(compiler, path, *workload(kind, 128), preserved=kept)
    assert counts == {"list": 0, "record": 0, "map": 0, "replace": 0}, counts


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        checks(Path(sys.argv[1]).resolve(), Path(folder) / "main.arn")
