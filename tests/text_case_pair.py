"""Compare a fixed-label substitution recipe with full Unicode conversion."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def workload(native):
    label = "Straße ÖL ΟΣ\0"
    literal = label.replace("\0", "\\0") * 32
    expression = "S"
    # Equivalent only for this label and context. No claim of general casing.
    for old, new in zip("SÖLΟΣ", "sölος"):
        expression = f'string.replace({expression}, "{old}", "{new}")'
    if native:
        expression = "string.lower(S)"
    return f"""LEARN IT WELL LABEL(S: string) string
    TAKE IT BACK {expression}

IT'S SHOWTIME
    STAY HERE S = "{literal}"
    LIQUID METAL I = 0
    LIQUID METAL TOTAL = 0
    REPEAT I < 4096
        TOTAL += string.length(LABEL(S))
        I += 1
    TALK TO THE HAND TOTAL
    TALK TO THE HAND LABEL(S)
""", f"{len(label)*32*4096}\n{label.lower()*32}\n".encode()


if len(sys.argv) != 3:
    sys.exit("usage: text_case_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "label.arn"
    binaries = [path.with_name(f"app{i}") for i in range(2)]
    for i, compiler in enumerate(sys.argv[1:]):
        source, expected = workload(i)
        path.write_text(source)
        run([compiler, "build", path, "-o", binaries[i], "--release"], b"")
    samples = [[], []]
    for pair in range(10):
        for i in (pair % 2, 1-pair % 2):
            elapsed = run([binaries[i]], expected)
            if pair:
                samples[i].append(elapsed)
    before, after = map(stats, samples)
    print(before, after, "warning", slow(before, after))
