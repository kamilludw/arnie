"""Validate generated map operations against insertion-ordered Python dicts."""
import random
import subprocess
import sys
import tempfile
from pathlib import Path


def check(compiler, n, root):
    rng = random.Random(111)
    program = ["IT'S SHOWTIME", "    LIQUID METAL m: {string: int} = {}",
               f"    REPEAT map.length(m) < {n}",
               '        m = map.put(m, "{map.length(m)}", map.length(m))',
               "    STAY HERE original = m"]
    m = {str(i): i for i in range(n)}
    old = m.copy()
    expected = []
    for i in range(32):
        key = str(rng.randrange(n))
        for k in [key, key, "absent"]:
            program.append(f'    m = map.delete(m, "{k}")')
            m.pop(k, None)
            program.append(f'    TALK TO THE HAND m["{k}"] == NO CHANCE')
            expected.append("AFFIRMATIVE")
        for value in [i, i+1]:
            program.append(f'    m = map.put(m, "{key}", {value})')
            m[key] = value
    for name, table in [("m", m), ("original", old)]:
        program.extend([f"    TALK TO THE HAND map.length({name})",
                        f"    REPEAT key, value in {name}",
                        f"        STAY HERE found = {name}[key]",
                        "        WHAT IF THIS IS A DREAM found != NO CHANCE",
                        '            TALK TO THE HAND "{key} {value} {found}"'])
        expected.append(str(len(table)))
        expected.extend(f"{k} {v} {v}" for k, v in table.items())
    source = root / "cycles.arn"
    source.write_text("\n".join(program)+"\n")
    c = root / "cycles.c"
    c.write_bytes(subprocess.check_output([compiler, "emit-c", source]))
    exe = root / "cycles"
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_MAP_STATS", c, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == expected
    stats = dict(field.split("=") for field in p.stderr.split())
    assert int(stats["growths"]) > 0 and int(stats["probes"]) >= 2*n
    assert int(stats["max_probe"]) > 1
    print(n, p.stderr.strip())


with tempfile.TemporaryDirectory() as directory:
    for size in ((1000,) if "--small" in sys.argv else (1000, 10000, 100000)):
        check(sys.argv[1], size, Path(directory))
