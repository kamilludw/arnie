"""Check descriptor identity and cleanup across a scoped open and a normal read."""
from pathlib import Path
import subprocess
import sys
import tempfile


program = """DO IT LEARN IT WELL VISIT(H: int) int
    TALK TO THE HAND "visited"
    TAKE IT BACK H

DO IT LEARN IT WELL PATH() string
    TALK TO THE HAND "path"
    TAKE IT BACK "link"

IT'S SHOWTIME
    STAY HERE _, _, ERR = ioWithStream(PATH(), NEGATIVE, VISIT)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Open
    STAY HERE R, OPEN = ioReader("regular")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND R
        TALK TO THE HAND ioClose(R) == NO CHANCE
        TALK TO THE HAND ioClose(R) != NO CHANCE
"""

# Replace the path after fopen. A path check would now see an empty file.
probe = """#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static int previous = -1;
static FILE *open_and_swap(const char *name, const char *mode) {
    if (previous >= 0) {
        assert(fcntl(previous,F_GETFD) == -1 && errno == EBADF);
    }
    FILE *f = fopen(name,mode);
    assert(f);
    previous = fileno(f);
    if (!strcmp(name,"link")) assert(!rename("replacement","link"));
    return f;
}
#define fopen open_and_swap
#include "generated.c"
"""

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    path.write_text(program)
    (root / "dir").mkdir()
    (root / "link").symlink_to("dir")
    (root / "empty").touch()
    (root / "replacement").symlink_to("empty")
    (root / "regular").symlink_to("empty")

    def invoke(*args):
        p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True, timeout=15)
        assert not p.returncode and not p.stderr, p
        return p.stdout

    assert invoke("fmt", "--stdout") == program
    (root / "generated.c").write_text(invoke("emit-c"))
    (root / "probe.c").write_text(probe)
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "probe.c", "-o", "probe"], cwd=d, check=True)
    p = subprocess.run(["./probe"], cwd=d, capture_output=True, text=True, timeout=10)
    assert not p.returncode and not p.stderr and p.stdout == "path\nAFFIRMATIVE\n1\nAFFIRMATIVE\nAFFIRMATIVE\n", p
    assert (root / "link").samefile(root / "empty")
