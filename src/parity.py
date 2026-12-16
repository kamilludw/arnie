"""Compare two compiler executables without writing to their source inputs."""
from pathlib import Path
import subprocess
import sys

candidate, reference, *files = sys.argv[1:]
differences = 0
for name in files:
    if not Path(name).is_file():
        sys.exit(2)
    for args in (["check", name], ["check", name, "--json"], ["emit-c", name],
                 ["fmt", name, "--stdout"], ["fmt", name, "--check"]):
        try:
            left, right = [subprocess.run([exe, *args], capture_output=True, timeout=60)
                           for exe in (candidate, reference)]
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
