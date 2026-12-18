"""Differential fixtures and deliberately broken reference."""
from pathlib import Path
import subprocess
import tempfile

from emitter_compat import compare

a = Path("build/arnie").resolve()
ref = Path("build/bootstrap").resolve()
with tempfile.TemporaryDirectory() as tmp:
    fixtures = sorted(Path("examples").rglob("*.arn")) + sorted(Path("src/syntax").glob("*.arn"))
    for i, body in enumerate(['TALK TO THE HAND "bad', 'STAY HERE n: int = NEGATIVE',
                              'TALK TO THE HAND "x{1+2}"#ok', 'TALK TO THE HAND 1 +']):
        file = Path(tmp, f'odd "name {i}.arn')
        file.write_bytes(("IT'S SHOWTIME\r\n  " + body).encode())
        fixtures.append(file)
    subprocess.run(["build/mixed", "parity", ref, *fixtures], check=True)
    subprocess.run([a, "parity", "build/independent", *fixtures], check=True)
    for source in fixtures:
        golden = Path("tests/output", source.stem + ".txt")
        expected = golden.read_bytes() if source.parent == Path("examples") else None
        compare(a, ref, source, expected=expected)
    first = subprocess.check_output([a, "fmt-driver", "src/driver.arn"])
    assert first == subprocess.check_output([ref, "fmt-driver", "src/driver.arn"])
    copy = Path(tmp, "copy.arn")
    copy.write_bytes(first)
    assert first == subprocess.check_output([a, "fmt-driver", copy])
    result = subprocess.run([a, "parity", "/usr/bin/true", fixtures[0]], capture_output=True)
    assert result.returncode == 1 and b"emit-c" in result.stdout
    assert subprocess.run([a, "parity", ref, Path(tmp, "absent")]).returncode == 2
    for text in ['"hello {42 # trailing', '"{' * 129 + '0']:
        copy.write_text("IT'S SHOWTIME\n  TALK TO THE HAND " + text)
        runs = [subprocess.run([exe, "fmt", copy, "--stdout"], capture_output=True)
                for exe in (a, ref)]
        assert all(p.returncode == 1 for p in runs)
        assert runs[0].stderr == runs[1].stderr, [p.stderr for p in runs]
