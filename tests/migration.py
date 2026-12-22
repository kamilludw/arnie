"""Check migration safety on the standalone helper and both drivers."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
helper = [sys.executable, "tools/migrate_names.py", "--compiler", compiler]
driver = [compiler, "migrate"]
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    output = root / "destination"
    for command in (helper, driver):
        result = subprocess.run([*command, "examples/assets", "--output", output], capture_output=True)
        assert result.returncode == 1 and b"arnie.mod" in result.stderr, result
        assert not output.exists() and not result.stdout

    source = root / "main.arn"
    for length in (63, 64):
        old = "a" * (length - 3) + "Id"
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE {old} = 42\n    TALK TO THE HAND {old}\n")
        result = subprocess.run([*driver, source], capture_output=True)
        if length == 63:
            assert result.returncode == 0 and b"A" * 60 + b"_ID" in result.stdout, result
        else:
            assert result.returncode == 1 and b"unsafe rename" in result.stderr, result

    source.write_text("IT'S SHOWTIME\n    STAY HERE oldId: int = AFFIRMATIVE\n    TALK TO THE HAND oldId\n")
    result = subprocess.run([*driver, source, "--output", output], capture_output=True)
    assert result.returncode == 1 and result.stderr and not output.exists(), result

    subprocess.run([*driver, "tests/legacy/examples/match.arn", "--output", output],
                   stdout=subprocess.PIPE, check=True)
    migrated = output / "match.arn"
    assert "SENT(_, COUNT)" in migrated.read_text()
    subprocess.run([compiler, "--strict-names", "fmt", migrated, "--check"], check=True)
    assert subprocess.check_output([compiler, "--strict-names", "run", migrated]) == b"0\n3\n"
