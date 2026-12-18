"""Strict parity must include the selected grammar in every child invocation."""
from pathlib import Path
import subprocess
import sys
import tempfile


def exercise(binary):
    binary = Path(binary).resolve()
    upper, legacy = "--names=uppercase", "--names=legacy"
    target = "--reference-names=uppercase"
    old = "--reference-names=legacy"
    native = "--reference-names=native"

    def invoke(mode, *args, status=0):
        p = subprocess.run([binary, mode, "parity", *args], capture_output=True, timeout=60)
        assert p.returncode == status, (args, p.returncode, p.stdout[:300], p.stderr[:200])
        if status != 2:
            assert not p.stderr, p.stderr
        return p.stdout

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / 'same "name"; test.arn'
        bad = root / "bad.arn"
        bad.write_bytes(b"IT'S SHOWTIME\r\n    TALK TO THE HAND MISSING\r\n")
        for mode, ref, wrong, example in [(upper, target, old, "tools/target/read_id.arn"),
                                          (legacy, old, target, "examples/naming.arn")]:
            original = Path(example).read_bytes()
            src.write_bytes(original)
            assert invoke(mode, ref, binary, src, bad) == b"parity: 2 inputs, 0 differences\n"
            differences = invoke(mode, wrong, binary, src, status=1)
            for command in ("check", "emit-c", "fmt"):
                assert (command + " " + str(src)).encode() in differences, differences
            assert b"--json" in differences and b"--stdout" in differences and b"--check" in differences
            assert src.read_bytes() == original
        assert invoke(legacy, "build/arnie", src) == b"parity: 1 inputs, 0 differences\n"
        assert invoke(legacy, native, "build/arnie", src) == b"parity: 1 inputs, 0 differences\n"

        src.write_bytes(Path("tools/target/read_id.arn").read_bytes())
        assert b"emit-c" in invoke(upper, native, "build/arnie", src, status=1)
        # A native reference receives no selector. Forward to an explicit
        # uppercase compiler and perturb only two observed byte streams.
        ref = root / "trusted reference"
        ref.write_text(f"""#!/usr/bin/env python3
import subprocess, sys
p = subprocess.run([{str(binary)!r}, '--names=uppercase', *sys.argv[1:]], capture_output=True)
sys.stdout.buffer.write(p.stdout + (b' ' if sys.argv[1] == 'emit-c' and not p.returncode else b''))
sys.stderr.buffer.write(p.stderr + (b' ' if sys.argv[-1] == '--json' and p.returncode == 1 else b''))
sys.exit(p.returncode)
""")
        ref.chmod(0o755)
        report = invoke(upper, native, ref, src, bad, status=1)
        assert report == (f"emit-c {src} stdout differs\ncheck {bad} --json stderr differs\n"
                          "parity: 2 inputs, 2 differences\n").encode(), report
        for args in [(), (target,), (target, binary), (binary, src),
                     ("--reference-names=auto", binary, src), (target, old, binary, src),
                     (target, binary, root), (native, root / "missing", src),
                     (target, "build/arnie", src)]:
            invoke(upper, *args, status=2)
        assert bad.read_bytes() == b"IT'S SHOWTIME\r\n    TALK TO THE HAND MISSING\r\n"


if __name__ == "__main__":
    exercise(sys.argv[1])
