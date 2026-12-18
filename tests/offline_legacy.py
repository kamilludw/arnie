"""Both staged links must select grammar explicitly, even after relocation."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def exercise(binary, mixed):
    legacy = "--names=legacy"
    uppercase = "--names=uppercase"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        app = work / "relocated compiler"
        shutil.copy(binary, app)
        path = work / "same.arn"

        def run(*args, status=0, error=b""):
            result = subprocess.run([app, *args], cwd=work, capture_output=True, timeout=60)
            if (result.returncode != status or (error and error not in result.stderr)
                    or (not error and result.stderr) or (status and result.stdout)):
                raise ValueError((binary, args, result.returncode, result.stderr[:180]))
            return result.stdout

        if not mixed:
            # The linked independent host checks complete diagnostic bytes.
            expected = subprocess.run([ROOT / "build/arnie"], capture_output=True)
            actual = subprocess.run([app, legacy], cwd=work, capture_output=True)
            if (actual.returncode, actual.stdout, actual.stderr) != (2, b"", expected.stderr):
                raise ValueError(("legacy usage changed", actual.stderr[:100], expected.stderr[:100]))
        if run(legacy, "run", ROOT / "examples/namemode.arn") != b"items 42\n":
            raise ValueError("legacy execution")
        identity = (b"driver=arnie scanner=arnie checker=c emitter=c\n" if mixed else
                    b"driver=arnie scanner=arnie checker=arnie emitter=arnie\n")
        for selector, count in (((), 12), ((uppercase,), 12), ((legacy,), 11)):
            if run(*selector, "--build-info") != identity:
                raise ValueError("wrong host")
            if json.loads(run(*selector, "conformance")) != {"cases": count, "divergences": []}:
                raise ValueError("wrong conformance corpus")
        for args in [(legacy,), ("--names=other", "--build-info"), (uppercase, legacy, "check", path),
                     (legacy, legacy, "check", path)]:
            run(*args, status=2, error=b"usage:")
        for source, accepted, refused in [(ROOT / "examples/namemode.arn", [(legacy,)], [(), (uppercase,)]),
                                          (ROOT / "tools/target/namemode.arn", [(), (uppercase,)], [(legacy,)])]:
            original = source.read_bytes()
            path.write_bytes(original)
            for selector in accepted:
                if run(*selector, "run", path) != b"items 42\n":
                    raise ValueError("changed execution")
                run(*selector, "fmt", path, "--check")
            for selector in refused:
                run(*selector, "check", path, status=1, error=b"E004")
            if path.read_bytes() != original:
                raise ValueError("source changed")
        for unit, action in (("scanner", "scanner-ir" if mixed else "emit-c"),
                             ("driver", "driver-project-ir" if mixed else "driver-c")):
            data = run(legacy, action, ROOT / "src" / (unit + ".arn"))
            if data != (ROOT / "seed" / (unit + ".c")).read_bytes():
                raise ValueError(("legacy seed mismatch", unit))
        run(legacy, "emit-c", ROOT / "src/driver.arn", status=1, error=b"driver")
