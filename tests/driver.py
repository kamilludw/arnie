"""Check the native driver at the process boundary."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="driver test ") as directory:
    root = Path(directory)
    source = root / "test file.arn"
    source.write_text("""IT'S SHOWTIME
    STAY HERE first, e1 = ioArgument(0)
    STAY HERE second, e2 = ioArgument(1)
    WHAT IF THIS IS A DREAM e1 == NO CHANCE
        TALK TO THE HAND first
    WHAT IF THIS IS A DREAM e2 == NO CHANCE
        TALK TO THE HAND second
    ioStatus(37)
""")

    def invoke(*args, code=0, path=None):
        env = os.environ.copy()
        if path is not None:
            env["PATH"] = path
        result = subprocess.run([compiler, *args], cwd=root, env=env,
                                capture_output=True, timeout=20)
        assert result.returncode == code, result
        return result

    result = invoke("run", source, "--", "", "--jobs", code=37)
    assert result.stdout == b"\n--jobs\n" and not result.stderr
    assert invoke("run", source, "extra", code=2).stderr.startswith(b"usage:")
    assert invoke("run", "missing", "extra", code=2).stderr.startswith(b"usage:")
    # Keep sanitizer symbolization available while excluding the real cc.
    for tool in ("atos", "llvm-symbolizer"):
        if location := shutil.which(tool):
            (root / tool).symlink_to(location)
    assert invoke("run", source, path=directory, code=2).stderr.startswith(b"cc:")
    assert not invoke("check", source, path=directory).stdout
    assert b"int main(" in invoke("emit-c", source, path=directory).stdout
    tool = root / "cc"
    for body, expected in [("exit 17", 2), ("kill -TERM $$", 2),
                           ("printf '#!/bin/sh\\nkill -TERM $$\\n' > \"$7\"\n/bin/chmod +x \"$7\"", 143)]:
        tool.write_text('#!/bin/sh\n[ "$1" = -target ] && [ "$2" = arm64-apple-macos15.0 ] || exit 2\n'
                        'shift 2\nprintf "%s" "$7" > destination\n' + body + '\n')
        tool.chmod(0o755)
        invoke("run", source, path=directory, code=expected)
        dest = Path((root / "destination").read_text())
        assert dest.name == "program" and not dest.parent.exists()
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND missing\n")
    diagnostic = invoke("check", source, code=1).stderr
    assert diagnostic and invoke("run", source, "--", "arg", code=1).stderr == diagnostic
