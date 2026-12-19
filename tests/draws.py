"""Check indexed draws, effect checking and host entropy."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def draw(seed, index):
    mask = 2**64 - 1
    x = (seed + (index + 1) * 0x9E3779B97F4A7C15) & mask
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & mask
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
    return (x ^ (x >> 31)) >> 1


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """LEARN IT WELL DRAW(S: int, I: int) int
    TAKE IT BACK random  . at (S, I)

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND random.at(MARK(3), MARK(7))
    STAY HERE VALUE = random.entropy()
    WHAT IF THIS IS A DREAM VALUE != NO CHANCE
        TALK TO THE HAND VALUE >= 0
"""
    expected = ["3", "7", str(draw(3, 7)), "AFFIRMATIVE"]
    for seed in [-2**63, -1, 0, 42, 2**63-1]:
        for i in [-2**63, -1, 0, 1, 2**63-1]:
            source += f"    TALK TO THE HAND DRAW({seed}, {i})\n"
            expected.append(str(draw(seed, i)))
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    assert "getrandom(" not in c and "__linux__" not in c
    exe = path.with_suffix("")
    unsupported = c.replace("defined(__APPLE__)", "0").replace("#ifdef __APPLE__", "#if 0")
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe],
                   input=unsupported, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and not p.stderr and p.stdout.splitlines() == expected[:3] + expected[4:], p
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and not p.stderr and p.stdout.splitlines() == expected, p
    for call, code in [('at(0)', 'E021'), ('at("", 2)', 'E010'), ('at(0, NEGATIVE)', 'E010'),
                       ('entropy(1)', 'E021'), ('entropy() + 1', 'E010'), ('seed()', 'E004')]:
        invoke(["check"], f"IT'S SHOWTIME\n    TALK TO THE HAND random.{call}\n", code)
    invoke(["check"], """LEARN IT WELL DRAW() int?
    TAKE IT BACK random.entropy()

IT'S SHOWTIME
    TALK TO THE HAND DRAW() == NO CHANCE
""", "E018")
    assert "random_at(" in invoke(["emit-c"], "IT'S SHOWTIME\n    TALK TO THE HAND random . at(1, 2)\n")
    assert "random_at(" not in invoke(["emit-c"], """IT'S SHOWTIME
    TALK TO THE HAND "pseudorandom.at"
""")
