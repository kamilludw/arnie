"""Cross-emitter checks for trusted repository fixtures only."""
from pathlib import Path
import subprocess
import sys
import tempfile


def observe(command):
    p = subprocess.run(command, input=b"", capture_output=True, timeout=60)
    return p.returncode, p.stdout, p.stderr


def compare(candidate, reference, source, args=(), expected=None):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp, "program")
        for command in (["check", source], ["check", source, "--json"],
                        ["fmt", source, "--stdout"], ["fmt", source, "--check"],
                        ["emit-c", source]):
            left, right = [observe([tool, *command]) for tool in (candidate, reference)]
            assert left[0] in (0, 1) and left[0] == right[0], (command, left[0], right[0])
            assert left[2] == right[2], (command, left[2], right[2])
            if command[0] != "emit-c" or left[0]:
                assert left[1] == right[1], (command, "stdout")
                continue
            outputs = []
            for _, code, errors in (left, right):
                assert code and not errors, command
                subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe],
                               input=code, check=True, timeout=60)
                outputs.append(observe([exe, *args]))
                exe.unlink()
            assert outputs[0] == outputs[1], (source, outputs)
            assert outputs[0][0] == 0 and not outputs[0][2], (source, outputs)
            if expected is not None:
                assert outputs[0][1] == expected, (source, outputs)
            else:
                assert outputs[0][1], (source, "empty output")


if __name__ == "__main__":
    candidate, reference, bad = sys.argv[1:]
    compare(candidate, reference, "src/scanner.arn", ["examples/interfaces.arn"])
    compare(candidate, reference, bad)
