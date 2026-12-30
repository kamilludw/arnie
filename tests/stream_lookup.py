"""Exercise emitted stream ownership and count comparisons on both revisions."""
from pathlib import Path
import subprocess
import sys
import tempfile

program = """IT'S SHOWTIME
    STAY HERE _, _ = ioReader("main.arn")
    STAY HERE _, _ = ioTcpListen(0)
    STAY HERE _, _ = ioSqlPool(":memory:", 1)
    STAY HERE _, _ = ioSqlRequest(1, 1)
    STAY HERE _, _ = ioSqlCheckout(2)
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    path = root / "main.arn"
    path.write_text(program)
    code = subprocess.check_output([Path(sys.argv[1]).resolve(), "emit-c", path], text=True)
    assert code.count("(*p)->id != id") == 1
    (root / "main.c").write_text(code.replace("(*p)->id != id", "(++comparisons, (*p)->id != id)"))
    probe = Path(__file__).with_suffix(".c").resolve()
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-I", root, probe, "-lsqlite3", "-o", root / "probe"], check=True)
    subprocess.run(["./probe", *sys.argv[2:]], cwd=root, check=True, timeout=30)
