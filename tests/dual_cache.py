"""Exercise both cache orders with one path, unchanged bytes and identical C."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def exercise(binary):
    old, new = "--names=legacy", "--names=uppercase"
    version = Path("VERSION").read_text().strip()
    identities = {old: version, new: version + "+names.uppercase"}

    def invoke(mode, *args, status=0):
        result = subprocess.run([binary, mode, *args], capture_output=True, timeout=30)
        assert result.returncode == status, (mode, args, result.returncode, result.stderr[:200])
        assert not (result.stdout if status else result.stderr), args
        return result.stderr if status else result.stdout

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "same file.arn"
        original = b"IT'S SHOWTIME\n    TALK TO THE HAND 6 * 7\n"
        source.write_bytes(original)
        exe = root / "native"
        manifest = root / "report"
        code = invoke(old, "emit-c", source)
        assert code and invoke(new, "emit-c", source) == code
        for first, second in [(old, new), (new, old)]:
            cache = root / first
            query = ["explain", source, "--cache", cache]
            build = ["build", source, "-o", exe, "--cache", cache]
            assert invoke(first, *query) == b"miss root\n" and not cache.exists()
            for active, other in [(first, second), (second, first)]:
                assert invoke(active, *query) == b"miss root\n"
                raw = invoke(active, *build, "--manifest")
                report = json.loads(raw)
                assert report["toolchain"]["arnie"] == identities[active], report
                assert report["artifacts"]["c"] == hashlib.sha256(code).hexdigest()
                assert subprocess.check_output([exe]) == b"42\n"
                manifest.write_bytes(raw)
                before = exe.stat()
                assert invoke(active, *query) == b"hit root\n"
                assert invoke(active, *build, "--verify-manifest", manifest) == b""
                assert invoke(other, "build", source, "-o", exe, "--verify-manifest",
                              manifest, status=1) == b"manifest mismatch: toolchain\n"
                assert before.st_mtime_ns == exe.stat().st_mtime_ns
                assert manifest.read_bytes() == raw
                if active == old:
                    subprocess.run(["build/arnie", "build", source, "-o", exe,
                                    "--verify-manifest", manifest], check=True)
                    assert subprocess.check_output(["build/arnie", *query]) == b"hit root\n"
            entries = list(cache.glob("*.body"))
            assert len(entries) == 2
            for mode in (first, second):
                assert invoke(mode, *query) == b"hit root\n"
            # Copy a valid body to the other key. Verify the embedded key too.
            entries[0].write_bytes(entries[1].read_bytes())
            hits = [invoke(mode, *query) for mode in (old, new)]
            assert sorted(hits) == [b"hit root\n", b"miss root\n"]
            missing = (old, new)[hits.index(b"miss root\n")]
            invoke(missing, "build", source, "-o", exe, "--rebuild", cache)
            assert invoke(missing, *query) == b"hit root\n"
            assert source.read_bytes() == original

        project = "tools/target/modules"
        cache = root / "modules"
        invoke(new, "build", project, "-o", exe, "--cache", cache, "--jobs", "2")
        assert subprocess.check_output([exe]) == b"42\n"
        assert invoke(new, "explain", project, "--cache", cache) == b"hit root\nhit MATHS\n"
        before = exe.read_bytes()
        source.write_bytes(Path("examples/naming.arn").read_bytes())
        for action in (["build", source, "-o", exe], ["explain", source]):
            assert b"E004" in invoke(new, *action, "--cache", cache, status=1)
        assert exe.read_bytes() == before
        invoke(new, "build", project, "-o", exe, "--jobs", "0", status=2)
        invoke(new, "explain", project, "--cache", "", status=2)


if __name__ == "__main__":
    exercise(sys.argv[1])
