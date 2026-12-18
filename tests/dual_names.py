"""Check explicit grammar selection against an executable supplied by the caller."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def exercise(binary):
    def invoke(*args, status=0):
        p = subprocess.run([binary, *args], capture_output=True, timeout=60)
        assert p.returncode == status, (args, p.returncode, p.stderr[:220])
        assert not (p.stdout if status else p.stderr), args
        return p.stderr if status else p.stdout

    upper = "--names=uppercase"
    legacy = "--names=legacy"
    old = Path("examples/naming.arn")
    new = Path("tools/target/read_id.arn")
    assert invoke(upper, "run", new) == b"42\n"
    assert invoke(upper, "run", "tools/target/modules") == b"42\n"
    assert invoke(legacy, "run", "examples/modules.arn") == b"42\n"
    assert invoke("run", old) == invoke(legacy, "run", old) == b"42\n"
    assert invoke(legacy, "run", "examples/arguments.arn", "--", upper) == upper.encode() + b"\n"
    for mode, src in [(upper, new), (legacy, old)]:
        assert invoke(mode, "check", src) == b""
        assert invoke(mode, "fmt", src, "--stdout") == src.read_bytes()
        assert invoke(mode, "emit-c", src) == invoke(mode, "emit-c", src, "--jobs", "2")
        assert invoke(mode, "--build-info") == b"driver=arnie scanner=arnie checker=arnie emitter=arnie\n"
    for opts in [(), (legacy,)]:
        result = invoke(*opts, "check", new, "--json", status=1)
        assert json.loads(result)["code"] == "E004"
    for args in [(upper,), ("--names=auto", "run", old), (upper, legacy, "run", old),
                 (legacy, upper, "run", new), (upper, "parity", binary, new)]:
        invoke(*args, status=2)
    with tempfile.TemporaryDirectory() as tmp:
        same = Path(tmp, "Any file.arn")
        original = old.read_bytes()
        same.write_bytes(original)
        error = json.loads(invoke(upper, "check", same, "--json", status=1))
        start = original.index(b"User")
        assert (error["code"], error["file"], error["start"], error["end"]) == (
            "E004", str(same), start, start + 4), error
        invoke(upper, "fmt", same, status=1)
        assert same.read_bytes() == original
        same.write_bytes(new.read_bytes())
        assert invoke(upper, "run", same) == b"42\n"
        invoke(legacy, "emit-c", same, status=1)
        same.write_bytes(Path("tools/target/driver_probe.arn").read_bytes())
        for command in ("check", "emit-c"):
            assert b"E019" in invoke(upper, command, same, status=1)
        assert invoke(upper, "check-driver", same) == b""
        assert invoke(upper, "driver-c", same)
    for unit, action in [("scanner", "emit-c"), ("driver", "driver-c")]:
        assert invoke(legacy, action, f"src/{unit}.arn") == Path(f"seed/{unit}.c").read_bytes()


if __name__ == "__main__":
    exercise(sys.argv[1])
