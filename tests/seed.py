"""Exercise the default link with no handwritten compiler available."""
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(*args, status=0):
    result = subprocess.run(args, cwd=root, capture_output=True, timeout=180)
    assert result.returncode == status, (args, result.returncode, result.stderr[-500:])
    return result.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder in ("src", "seed", "tools"):
        shutil.copytree(folder, root / folder)
    for file in ("Makefile", "VERSION"):
        shutil.copy(file, root)
    (root / "src/arnie.c").unlink()
    for file in ("seed/scanner.c", "seed/driver.c", "seed/manifest.json"):
        path = root / file
        original = path.read_bytes()
        path.write_bytes(original + b" ")
        run("make", status=2)
        assert not (root / "build/arnie").exists()
        path.write_bytes(original)
    run("make")
    compiler = "build/arnie"
    symbols = run("nm", compiler).decode().splitlines()
    for symbol in ("arnie_driver", "arnie_tokens"):
        assert any(line.endswith(" T _" + symbol) or line.endswith(" T " + symbol) for line in symbols)
    for symbol in ("collect", "bodies", "compile", "next_line"):
        assert not any(line.split()[-1].lstrip("_") == symbol for line in symbols if line.strip())
    for unit, action in (("scanner", "emit-c"), ("driver", "driver-c")):
        expected = (root / "seed" / (unit + ".c")).read_bytes()
        assert run(compiler, action, "src/" + unit + ".arn") == expected
    assert not run(compiler, "emit-c", "src/driver.arn", status=1)
    (root / "answer.arn").write_text("IT'S SHOWTIME\n    TALK TO THE HAND 6 * 7\n")
    assert run(compiler, "run", "answer.arn") == b"42\n"
    shutil.copy("src/arnie.c", root / "src")
    shutil.rmtree(root / "build")
    shutil.rmtree(root / "seed")
    run("make", "fallback")
    assert run("build/bootstrap", "run", "answer.arn") == b"42\n"
    run("make", "build/mixed")
    for unit, action in (("scanner", "scanner-ir"), ("driver", "driver-project-ir")):
        assert run("build/mixed", action, "src/" + unit + ".arn") == Path("seed", unit + ".c").read_bytes()
