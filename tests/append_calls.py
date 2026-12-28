"""Exercise managed appends through a sole owner and a pinned prefix."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from call_updates import run


marker = b"static List list_extend(List a, void *item, size_t width, int type, int consume) {"


def workload(shared, n):
    pin = "        STAY HERE BEFORE = WORDS\n" if shared else ""
    length = "list.length(BEFORE)" if shared else "list.length(WORDS) - 1"
    return f"""IT'S SHOWTIME
    STAY HERE WORD = string.fromInt(91)
    LIQUID METAL WORDS = [WORD]
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < {n}
{pin}        WORDS = list.append(WORDS, WORD)
        TOTAL += {length}
        I += 1
    TALK TO THE HAND list.length(WORDS)
    TALK TO THE HAND TOTAL
    TALK TO THE HAND WORDS[{n}]
""", f"{n+1}\n{n*(n+1)//2}\n91\n".encode()


def verify(compiler, path, shared):
    program, expected = workload(shared, 1023)
    path.write_text(program)
    run(compiler, "fmt", path, "--check")
    assert run(compiler, "fmt", path, "--stdout") == path.read_bytes()
    code = run(compiler, "emit-c", path)
    assert code == run(compiler, "emit-c", path)
    assert code.count(marker) == 1
    code = code.replace(marker, marker + b' fputc(69,stderr);')
    unit = path.with_suffix(".c")
    unit.write_bytes(code)
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS",
        "-fsanitize=address,undefined", "-fno-sanitize-recover=all", unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
    assert p.stdout == expected and b" live=0 live_bytes=0 " in p.stderr, p
    calls, stats = p.stderr.split(b"LIST ")
    assert stats.startswith(b"copied_bytes=%d capacity_changes=11\n" % (16288 if shared else 0)), stats
    retains = 3061 if shared else 1025
    assert stats.endswith(b"retains=%d releases=%d\n" % (retains, retains+1)), stats
    assert calls == b"E"*11, (shared, len(calls))


def competing_writers(compiler, path):
    path.write_text("""LEARN IT WELL ADD(XS: [string], ITEM: string) bool
    LIQUID METAL NEXT = XS
    NEXT = list.append(NEXT, ITEM)
    TAKE IT BACK NEXT[2] == ITEM

IT'S SHOWTIME
    STAY HERE BASE = [string.fromInt(1)]
    STAY HERE PIN = BASE
    STAY HERE FORK = list.append(BASE, "b")
    HE HAD TO SPLIT
        STAY HERE LEFT = ADD(FORK, string.fromInt(2))
        STAY HERE RIGHT = ADD(FORK, string.fromInt(3))
    TALK TO THE HAND LEFT
    TALK TO THE HAND RIGHT
    TALK TO THE HAND list.length(PIN)
    TALK TO THE HAND list.length(FORK)
""")
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    assert code.count(marker) == 1 and b"#define ARNIE_PARALLEL 1" in code
    unit = path.with_suffix(".c")
    unit.write_bytes(code.replace(marker, marker + b' if (consume) fputc(69,stderr);'))
    exe = path.with_suffix("")
    run("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", unit, "-o", exe)
    # Both assignments target one snapshot's final slot. Exactly one writer
    # can claim it. The other must copy even if the winner already returned.
    for _ in range(8):
        p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
        assert p.stdout == b"AFFIRMATIVE\nAFFIRMATIVE\n1\n2\n", p
        assert p.stderr == b"E", p


def errors(compiler, path):
    program, _ = workload(True, 8)
    for item, diagnostic in [("42", b"E010"), ("WORDS[", b"E004")]:
        path.write_text(program.replace("WORDS, WORD)", f"WORDS, {item})"))
        p = subprocess.run([compiler, "check", path], capture_output=True, timeout=30)
        assert p.returncode == 1 and not p.stdout and diagnostic in p.stderr, p
    # The second append has spare capacity. Its item still faults before the write.
    path.write_text(program.replace("WORDS, WORD)", "WORDS, WORDS[I * 2])"))
    p = subprocess.run([compiler, "run", path], capture_output=True, timeout=30)
    assert p.returncode == 1 and not p.stdout and p.stderr == b"line 8: list range out of bounds\n", p


# Inject failures without crashing the test host. Use the same consuming call
# that the emitter chose for the loop, including its width and element tag.
def boundaries(compiler, path):
    program, _ = workload(False, 8)
    path.write_text(program)
    code = run(compiler, "emit-c", path).decode()
    call = re.search(r"List v\d+ = (\w+)\(v\d+,&v\d+,sizeof v\d+,(\d+)(,1)?\);", code)
    assert call
    unit = path.with_suffix(".c")
    unit.write_text(r"""
#include <stdlib.h>
#define abort() exit(42)
#define realloc(p,n) NULL
#define main entry
""" + code + r"""
#undef main
int main(int argc, char **argv) {
    String *item = NULL;
    Storage s = {.refs=1,.width=sizeof item};
    List xs = {&s,7};
    switch (*argv[1]) {
        case 'n': xs.length = INT64_MAX; break;
        case 'w': xs.length = SIZE_MAX/sizeof item; break;
        case 'r': s.refs = SIZE_MAX; arcList(xs,1); return 1;
        case 'a': s.used = s.capacity = 7; break;
    }
    if (xs.length != 7) {
        s.used = xs.length;
        s.capacity = s.used+1;
    }
    APPEND(xs,&item,sizeof item,TAG);
    return 1;
}
""".replace("APPEND", call[1]).replace("TAG", call[2] + (call[3] or "")))
    exe = path.with_suffix("")
    run("cc", "-std=c17", unit, "-o", exe)
    for mode in "nwra":
        p = subprocess.run([exe, mode], capture_output=True, timeout=30)
        assert p.returncode == 42 and not p.stdout and not p.stderr, (mode, p)
    # Keep final element traversal and header deallocation out of the
    # frequently emitted list retain/release helper.
    body = code.split("static void arcList(List a, int retain) {")[1].split("\n}")[0]
    assert "list_trim(" not in body and "free(" not in body, body


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "main.arn"
        errors(sys.argv[1], path)
        competing_writers(sys.argv[1], path)
        boundaries(sys.argv[1], path)
        for shared in (False, True):
            verify(sys.argv[1], path, shared)
