"""Measure native sort work and check managed keys against Python's stable sort."""
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile


def run(*args, status=0, **kwargs):
    p = subprocess.run(args, capture_output=True, text=True, timeout=60, **kwargs)
    assert p.returncode == status, p
    return p


def compile_probe(program):
    source.write_text(program)
    formatted = run(compiler, "fmt", source, "--stdout").stdout
    source.write_text(formatted)
    run(compiler, "fmt", source, "--check")
    assert run(compiler, "fmt", source, "--stdout").stdout == formatted
    code = run(compiler, "emit-c", source).stdout
    assert run(compiler, "emit-c", source).stdout == code
    # Observe selector inputs, comparisons, allocated entries and bulk copies.
    compare = "static int string_order("
    key = "static String * fn0(String * v1) {"
    alloc = "static OrderEntry *order_entries(uint64_t n) {"
    release = "static void order_release(OrderEntry *entries, size_t n) {"
    for needle in (key, compare, alloc, release):
        assert code.count(needle) == 1, needle
    code = code.replace(key, key + " puts(v1->bytes);")
    code = code.replace(compare, "static size_t comparisons, slots, copies;\n" + compare)
    code = re.sub(r"(static int string_order\(.*{)", r"\1 comparisons++;", code)
    code = code.replace(alloc, alloc + " slots += n;")
    code = code.replace(release, release + """
    printf("counts %zu %zu %zu\\n", comparisons, slots-n, copies);
    comparisons = slots = copies = 0;""")
    # Only count memcpy inside the sorting runtime, excluding list construction.
    start = code.index(alloc)
    end = code.index("typedef struct", start)
    order, count = re.subn(r"memcpy\(([^,]+),([^,]+),([^;]+)\);",
                           r"copies += (\3)/sizeof(OrderEntry); memcpy(\1,\2,\3);",
                           code[start:end])
    assert count
    code = code[:start] + order + code[end:]
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        "-DARNIE_ARC_STATS", "-x", "c", "-", "-o", exe, input=code)


def call(words):
    return "    SHOW([" + ", ".join(f'"{w}"' for w in words) + "])\n"


program = """LEARN IT WELL KEY(X: string) string
    TAKE IT BACK string.cut(X, "-")[0]

DO IT LEARN IT WELL SHOW(RAW: [string]) void
    STAY HERE XS = RAW.map((X: string) string => string.concat(X, "!"))
    STAY HERE YS = XS.sortby(KEY)
    REPEAT X in YS
        TALK TO THE HAND X
    REPEAT X in XS
        TALK TO THE HAND X
    TAKE IT BACK

IT'S SHOWTIME
"""
compiler = sys.argv[1]
rng = random.Random(74)
n = 65
cases = dict(empty=[], one=[0], sorted=range(n), reversed=reversed(range(n)),
             equal=[0]*n, descending_ties=[4, 3, 3, 2, 1],
             duplicates=[rng.randrange(4) for _ in range(n)],
             random=rng.sample(range(n), n))
inputs = {name: [f"{k:02}-{i}" for i, k in enumerate(keys)] for name, keys in cases.items()}
with tempfile.TemporaryDirectory() as tmp:
    source, exe = Path(tmp)/"sort.arn", Path(tmp)/"sort"
    compile_probe(program + call(["b-0", "fault", "a-2"]))
    failed = run(exe, status=1)
    assert failed.stdout == "b-0!\nfault!\n", failed
    assert "line 2: list range out of bounds" in failed.stderr, failed

    compile_probe(program + "".join(map(call, inputs.values())))
    result = run(exe)
    assert " live=0 live_bytes=0 " in result.stderr, result
    lines = iter(result.stdout.splitlines())
    counts = {}
    for name, raw in inputs.items():
        items = [item + "!" for item in raw]
        assert [next(lines) for _ in items] == items
        label, *values = next(lines).split()
        assert label == "counts"
        counts[name] = tuple(map(int, values))
        print(name, *counts[name])
        assert [next(lines) for _ in items] == sorted(items, key=lambda x: x.split("-")[0])
        assert [next(lines) for _ in items] == items
    assert not list(lines)
    # An already ordered result can share storage until one owner writes.
    source.write_text("""LEARN IT WELL KEY(X: string) string
    TAKE IT BACK string.concat(X, "!")

IT'S SHOWTIME
    LIQUID METAL XS = list.fill(3, string.concat("a", "!"))
    STAY HERE KEEP = XS.sortby(KEY)
    XS = list.put(XS, 0, "z")
    TALK TO THE HAND XS[0]
    TALK TO THE HAND KEEP[0]
    LIQUID METAL YS = KEEP
    REPEAT I, _ in KEEP
        YS = YS.sortby(KEY)
        TALK TO THE HAND YS[I]
""")
    run(compiler, "fmt", source, "--check")
    code = run(compiler, "emit-c", source).stdout
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        "-DARNIE_ARC_STATS", "-DARNIE_LIST_STATS", "-x", "c", "-", "-o", exe, input=code)
    reused = run(exe)
    assert reused.stdout == "z\n" + "a!\n"*4, reused
    assert " live=0 live_bytes=0 " in reused.stderr, reused
    assert "LIST copied_bytes=24 capacity_changes=2\n" in reused.stderr, reused

    for name in ("empty", "one", "sorted", "reversed", "equal"):
        assert counts[name] == (max(0, len(inputs[name])-1), 0, 0), name
    for name in ("descending_ties", "duplicates", "random"):
        length = len(inputs[name])
        comparisons, scratch, copies = counts[name]
        assert 0 < scratch <= length//2 and 0 < copies <= length//2 * length.bit_length()
