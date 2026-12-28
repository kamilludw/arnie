"""Check generated ownership boundaries and descriptors before process exit."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """DO IT LEARN IT WELL INNER(N: int) int
    STAY HERE LOCAL, ERR = ioReader("main.arn")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    WHAT IF THIS IS A DREAM N < 0
        HASTA LA VISTA, BABY 17
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK INNER(N - 1)
    STAY HERE _, FAILED = ioReader("missing")
    WHAT IF THIS IS A DREAM FAILED != NO CHANCE
        TAKE IT BACK LOCAL
    TAKE IT BACK -2

DO IT LEARN IT WELL CHECK(H: int) int
    STAY HERE BAD = ioClose(H)
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK -3
    STAY HERE ID = INNER(64)
    STAY HERE OLD = ioClose(ID)
    WHAT IF THIS IS A DREAM OLD == NO CHANCE
        TAKE IT BACK -4
    STAY HERE DATA, E = ioReadChunk(H, 1)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        TAKE IT BACK -5
    TAKE IT BACK bytes.length(DATA)

IT'S SHOWTIME
    STAY HERE N, CLOSE, OPEN = ioWithStream("main.arn", NEGATIVE, DO IT(H: int) int => CHECK(H))
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND CLOSE == NO CHANCE
        REPEAT X in [N].map((I: int) int => I + 1)
            TALK TO THE HAND X
"""


def run(*args, status=0):
    p = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=20)
    assert p.returncode == status and not p.stderr, p
    return p.stdout


def probe(source, expected, status, *libraries):
    (root / "main.arn").write_text(source)
    assert run(compiler, "fmt", "main.arn", "--stdout") == source
    code = run(compiler, "emit-c", "main.arn")
    # Compare live descriptor counts inside the process. A successful exit
    # alone would hide a leaked stream. Limit descriptors to catch any
    # accumulation across the 64 direct tail jumps.
    wrapped = code.replace("int main(int argc,char **argv)", "int entry(int argc,char **argv)")
    assert wrapped != code
    (root / "probe.c").write_text(wrapped + """
#include <dirent.h>
#include <sys/resource.h>
static int descriptors(void) {
    DIR *dir = opendir("/dev/fd");
    if (!dir) abort();
    int count = 0;
    while (readdir(dir)) count++;
    if (closedir(dir)) abort();
    return count;
}
int main(int argc,char **argv) {
    struct rlimit limit;
    if (getrlimit(RLIMIT_NOFILE,&limit)) abort();
    limit.rlim_cur = 32;
    if (setrlimit(RLIMIT_NOFILE,&limit)) abort();
    int before = descriptors();
    int status = entry(argc,argv);
    if (streams || descriptors() != before) abort();
    return status;
}
""")
    assert not run("cc", "-std=c17", "probe.c", "-o", "probe", *libraries)
    assert run("./probe", status=status) == expected
    return code


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    normal = probe(program, "AFFIRMATIVE\n2\n", 0)
    exiting = probe(program.replace("INNER(64)", "INNER(-1)"), "", 17)
    # The return precedes the opener in the source, but follows it on
    # the second iteration. The outer function owns the other reader.
    loop = probe("""DO IT LEARN IT WELL LOOP() int
    LIQUID METAL I = 0
    REPEAT
        WHAT IF THIS IS A DREAM I > 0
            TAKE IT BACK I
        STAY HERE H, ERR = ioReader("main.arn")
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK -1
        I = H

IT'S SHOWTIME
    STAY HERE H, ERR = ioReader("main.arn")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE OLD = ioClose(LOOP())
        WHAT IF THIS IS A DREAM OLD != NO CHANCE
            TALK TO THE HAND OLD == IoError.Argument
        TALK TO THE HAND ioClose(H) == NO CHANCE
""", "AFFIRMATIVE\nAFFIRMATIVE\n", 0)
    assert loop.count("ioMark = ioSerial;") == 2
    forwarded = probe("""DO IT LEARN IT WELL OPEN() (int, IoError?)
    TAKE IT BACK ioReader("main.arn")

DO IT LEARN IT WELL DATABASE() int
    STAY HERE DB, ERR = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK DB

DO IT LEARN IT WELL LISTENER() int
    STAY HERE SOCKET, ERR = ioTcpListen(0)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK SOCKET

IT'S SHOWTIME
    STAY HERE H, ERR = OPEN()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        REPEAT ID in [H, DATABASE(), LISTENER()]
            STAY HERE OLD = ioClose(ID)
            WHAT IF THIS IS A DREAM OLD != NO CHANCE
                TALK TO THE HAND ID > 0 && OLD == IoError.Argument
""", "AFFIRMATIVE\n" * 3, 0, "-lsqlite3")
    assert forwarded.count("ioMark = ioSerial;") == 3
    for code in (normal, exiting):
        owner = code[code.index("static int64_t fn0(int64_t v"):code.index("static int64_t fn1(int64_t v")]
        assert "ioMark = ioSerial;" in owner and "goto restart;" in owner
        assert "ioCleanup(ioMark);" in owner
        rest = code[code.index("static int64_t fn1(int64_t v"):]
        assert len(re.findall(r"^int64_t lambda\d+_\d+\(String \*env", rest, re.M)) == 2
        assert "ioMark" not in rest and "ioCleanup" not in rest and "ioSerial" not in rest
