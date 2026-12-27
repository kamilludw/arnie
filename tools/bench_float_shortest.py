"""Compare both float formatters in release builds of the same compiler."""
import json
from pathlib import Path
import sys
import tempfile

from bench import run, stats


def pair(root, compiler, x):
    calls = 50000
    outputs = {"fromFloat": format(x, ".17g"), "fromFloatShortest": repr(x)}
    samples = {name: [] for name in outputs}
    for name in outputs:
        source = root / "main.arn"
        source.write_text(f"""IT'S SHOWTIME
    LIQUID METAL N = {calls}
    LIQUID METAL TOTAL = 0
    REPEAT N > 0
        TOTAL += string.length(string.{name}({x}))
        N -= 1
    TALK TO THE HAND string.{name}({x})
    TALK TO THE HAND TOTAL
""")
        run([compiler, "build", source, "-o", root / name, "--release"], b"")
    for i in range(10):
        for name in list(outputs)[::1 if i % 2 else -1]:
            text = outputs[name]
            elapsed = run([root / name], f"{text}\n{calls * len(text)}\n".encode())
            if i:
                samples[name].append(elapsed)
    return {name: dict(text=outputs[name], **stats(samples[name])) for name in outputs}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps([pair(Path(root), sys.argv[1], x)
                          for x in (0.3, 1.2345678901234567)], indent=2))
