"""Compare checked list construction against equivalent native append loops."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def program(concat, bulk):
    setup = """    LIQUID METAL XS: [int] = []
    REPEAT list.length(XS) < 2048
        XS = list.append(XS, list.length(XS))
""" if concat else ""
    if concat:
        build = ("        STAY HERE YS = list.concat(XS, XS)" if bulk else
                 """        LIQUID METAL YS = XS
        REPEAT X in XS
            YS = list.append(YS, X)""")
    else:
        build = ("        STAY HERE YS = list.fill(4096, I)" if bulk else
                 """        LIQUID METAL YS: [int] = []
        REPEAT list.length(YS) < 4096
            YS = list.append(YS, I)""")
    return f"""IT'S SHOWTIME
{setup}    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < 1000
{build}
        REPEAT X in YS
            TOTAL += X
        I += 1
    TALK TO THE HAND TOTAL
"""


def compare(root, concat):
    expected = (2 * sum(range(2048)) * 1000 if concat else 4096 * sum(range(1000)))
    output = f"{expected}\n".encode()
    samples = {}
    for index, compiler in enumerate(sys.argv[1:]):
        source = root / "build.arn"
        source.write_text(program(concat, index))
        exe = root / f"app{index}"
        run([compiler, "build", source, "-o", exe, "--release"], b"")
        samples[exe] = []
        code = subprocess.check_output([compiler, "emit-c", source])
        probe = root / "probe"
        subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_LIST_STATS", "-x", "c",
                        "-", "-o", probe], input=code, check=True)
        p = subprocess.run([probe], capture_output=True, check=True, timeout=60)
        assert p.stdout == output
        match = re.fullmatch(rb"LIST copied_bytes=(\d+) capacity_changes=(\d+)\n", p.stderr)
        assert match, p
        copied, growths = map(int, match.groups())
        assert copied == ((index+1)*2048*8*1000 if concat else 0)
        assert growths == (12+1000 if concat else 1000 if index else 13000)
        print(compiler, expected, copied, growths)
    for trial in range(10):
        for exe in list(samples)[::1 if trial % 2 else -1]:
            elapsed = run([exe], output)
            if trial:
                samples[exe].append(elapsed)
    baseline, candidate = map(stats, samples.values())
    print("concat" if concat else "fill", baseline, candidate, "warning", slow(baseline, candidate))


if len(sys.argv) != 3:
    sys.exit("usage: list_build_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    compare(Path(folder), False)
    compare(Path(folder), True)
