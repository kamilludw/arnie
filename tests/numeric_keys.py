"""Check generated map and set probes against ordered Python dictionaries."""
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

prefix = """IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("keys")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE TEXT = string.decode(DATA)
        WHAT IF THIS IS A DREAM TEXT != NO CHANCE
            STAY HERE KEYS = string.split(TEXT, "\\n")
            STAY HERE FIRST = KEYS[0]
"""

programs = {
    "map": """            LIQUID METAL M: {string: int} = {}
            REPEAT I, K in KEYS
                M = map.put(M, K, I)
            STAY HERE OLD = M
            M = map.delete(M, FIRST)
            TALK TO THE HAND M[FIRST] == NO CHANCE
            M = map.put(M, FIRST, -1)
            REPEAT K, V in M
                STAY HERE HIT = M[K]
                WHAT IF THIS IS A DREAM HIT != NO CHANCE
                    TALK TO THE HAND "{K} {V} {HIT}"
            REPEAT K, V in OLD
                TALK TO THE HAND "{K} {V}"
""",
    "set": """            LIQUID METAL S: {string} = {}
            REPEAT K in KEYS
                S = set.add(S, K)
            STAY HERE OLD = S
            S = set.delete(S, FIRST)
            TALK TO THE HAND !set.contains(S, FIRST)
            S = set.add(S, FIRST)
            REPEAT K in S
                WHAT IF THIS IS A DREAM set.contains(S, K)
                    TALK TO THE HAND K
            REPEAT K in OLD
                TALK TO THE HAND K
"""
}


def build(kind):
    source.write_text(prefix + programs[kind])
    source.write_bytes(subprocess.check_output([compiler, "fmt", source, "--stdout"]))
    subprocess.run([compiler, "fmt", source, "--check"], check=True)
    code = subprocess.check_output([compiler, "emit-c", source]).decode()
    # Collect bucket-search lengths without adding counters to production builds.
    report = "static void map_report(void) {"
    probe = "static void map_probe(size_t n) {"
    assert code.count(report) == code.count(probe) == 1
    code = code.replace(report, "static size_t bins[4];\n" + report + r"""
    fprintf(stderr,"bins=%zu,%zu,%zu,%zu\n",bins[0],bins[1],bins[2],bins[3]);""")
    code = code.replace(probe, probe + "\n    ++bins[n == 1 ? 0 : n <= 4 ? 1 : n <= 16 ? 2 : 3];")
    subprocess.run(["cc", "-std=c17", "-DARNIE_MAP_STATS", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, text=True, check=True)


def check(kind, family, keys):
    (root / "keys").write_bytes("\n".join(keys).encode())
    result = subprocess.run([exe], cwd=root, capture_output=True, check=True, timeout=15)
    old = {key: i for i, key in enumerate(keys)}
    new = old.copy()
    del new[keys[0]]
    new[keys[0]] = -1
    expected = ["AFFIRMATIVE"]
    if kind == "map":
        expected.extend(f"{k} {v} {v}" for k, v in new.items())
        expected.extend(f"{k} {v}" for k, v in old.items())
    else:
        expected.extend(new)
        expected.extend(old)
    assert result.stdout == ("\n".join(expected) + "\n").encode(), (kind, family)
    stats = result.stderr.decode()
    assert " live=0 live_bytes=0 " in stats, stats
    match = re.search(r"growths=(\d+) probes=(\d+) max_probe=(\d+)", stats)
    growths, probes, longest = map(int, match.groups())
    bins = list(map(int, re.search(r"bins=([\d,]+)", stats)[1].split(",")))
    n = len(old)
    print(kind, family, n, match[0], bins)
    assert growths == (n - 1).bit_length() - 1
    assert 0 < bins[0] < sum(bins) <= probes
    if longest > 100 or probes > 3 * sum(bins):
        failures.append((kind, family, n, probes, longest))


compiler = sys.argv[1]
failures = []
rng = random.Random(63)
ordinary = ["item-" + format(rng.getrandbits(64), "016x") for _ in range(4097)]
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source = root / "table.arn"
    exe = root / "table"
    for kind in programs:
        build(kind)
        check(kind, "bytes", ["1", "01", "1\0", "1\0x", "1\0y", "١", "", "é", "é", "01",
                              "0" * 100 + "1", "18446744073709551616", "18446744073709551617"])
        for n in (1023, 1024, 1025, 4095, 4096, 4097):
            check(kind, "decimal", [str(i) for i in range(n)])
            check(kind, "padded", [f"{i:08d}" for i in range(n)])
            check(kind, "ordinary", ordinary[:n])
    source.write_text('IT\'S SHOWTIME\n    TALK TO THE HAND {"01": 1}[1] == NO CHANCE\n')
    bad = subprocess.run([compiler, "check", source], capture_output=True)
    assert bad.returncode == 1 and not bad.stdout and b"E010" in bad.stderr, bad
assert not failures, failures
