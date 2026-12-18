"""Compare two compiler executables without writing to their source inputs."""
from pathlib import Path
import subprocess
import sys

operands = sys.argv[1:]
mode = None
if operands and operands[0] == "":
    if len(operands) < 5 or operands[1] not in ("legacy", "uppercase"):
        sys.exit(2)
    mode = operands[1]
    operands = operands[2:]
if len(operands) < 3:
    sys.exit(2)
candidate, reference, *files = operands
left_command = [candidate]
right_command = [reference]
if mode:
    left_command.append("--names=" + mode)
    if reference.startswith("--reference-names="):
        grammar = reference.split("=", 1)[1]
        if grammar not in ("uppercase", "legacy", "native") or len(files) < 2:
            sys.exit(2)
        reference, *files = files
        if reference.startswith("--reference-names="):
            sys.exit(2)
        right_command = [reference]
        if grammar != "native":
            right_command.append("--names=" + grammar)
    elif mode == "uppercase":
        sys.exit(2)
differences = 0
for name in files:
    if not Path(name).is_file():
        sys.exit(2)
    for args in (["check", name], ["check", name, "--json"], ["emit-c", name],
                 ["fmt", name, "--stdout"], ["fmt", name, "--check"]):
        try:
            left, right = [subprocess.run([*command, *args], capture_output=True, timeout=60)
                           for command in (left_command, right_command)]
        except (OSError, subprocess.TimeoutExpired) as error:
            print(error, file=sys.stderr)
            sys.exit(2)
        if any(p.returncode not in (0, 1) for p in (left, right)):
            print("command failed:", args, file=sys.stderr)
            sys.exit(2)
        for field in ("returncode", "stdout", "stderr"):
            if getattr(left, field) != getattr(right, field):
                differences += 1
                print(*args, field, "differs")
print(f"parity: {len(files)} inputs, {differences} differences")
sys.exit(int(bool(differences)))
