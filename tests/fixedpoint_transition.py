"""Run with PYTHONPATH=. from a Git checkout containing the frozen fallback."""
import os
from pathlib import Path
import tempfile

from tools.fixedpoint import main, run

repo = Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    try:
        main(root)
        old = root / "fallback/build/arnie"
        initial = (b"#ifdef ARNIE_SCANNER\n" + run(old, "scanner-ir", "src/scanner.arn") +
                   b"#else\n" + run(old, "driver-project-ir", "src/driver.arn") + b"#endif\n")
        assert (root / "1/roots.c").read_bytes() == initial
        seed = (b"#ifdef ARNIE_SCANNER\n" + (repo / "seed/scanner.c").read_bytes() +
                b"#else\n" + (repo / "seed/driver.c").read_bytes() + b"#endif\n")
        for stage in ("1", "2", "3", "offline"):
            compiler = root / stage / "compiler"
            assert run(compiler, "rebuild-c") == seed
            assert run(compiler, "run", "examples/interfaces.arn") == Path("tests/output/interfaces.txt").read_bytes()
    finally:
        os.chdir(repo)
