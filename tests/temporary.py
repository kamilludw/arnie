"""Exercise native temporary scopes and inspect the live filesystem."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
body = """DO IT LEARN IT WELL USE(PATH: string) int
    TALK TO THE HAND PATH
    TAKE IT BACK -9

"""


def invoke(command, source, code=None):
    path.write_text(source)
    p = subprocess.run([compiler, *command.split(), path], text=True, capture_output=True)
    if code:
        assert p.returncode == 1 and code in p.stderr, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / "main.arn"
    entry = "IT'S SHOWTIME\n    "
    source = body + """DO IT LEARN IT WELL PARENT() string
    TALK TO THE HAND "start"
    TAKE IT BACK "work/"

IT'S SHOWTIME
    STAY HERE N, C, E = ioWithTempDir(PARENT(), USE)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND C == NO CHANCE
"""
    canonical = invoke("fmt --stdout", source)
    assert canonical == invoke("fmt --stdout", canonical)
    (root / "work").mkdir()
    p = subprocess.run([compiler, "run", path], cwd=root, text=True, capture_output=True)
    assert p.returncode == 0 and not p.stderr, p
    first, name, status, clean = p.stdout.splitlines()
    assert (first, Path(name).parent, status, clean) == ("start", Path("work"), "-9", "AFFIRMATIVE")
    assert not any((root / "work").iterdir())
    call = 'ioWithTempFile("work", USE)'
    for statement, code in [
        ('STAY HERE _, _, _ = ioWithTempDir(0, USE)', 'E010'),
        ('STAY HERE _, _, _ = ioWithTempFile(".", 0)', 'E010'),
        ('STAY HERE _, _, _ = ioWithTempDir(".")', 'E021'),
        (f'STAY HERE N, _, _ = {call}', 'E020'),
        (f'STAY HERE N, _, E = {call}\n    TALK TO THE HAND N', 'E010'),
        (f'STAY HERE _, C, E = {call}\n    TALK TO THE HAND C == NO CHANCE', 'E010'),
    ]:
        invoke("check", body + entry + statement + "\n", code)
    invoke("check", body + f"""LEARN IT WELL PURE() int
    STAY HERE _, _, _ = {call}
    TAKE IT BACK 0

""" + entry + "TALK TO THE HAND PURE()\n", "E018")
    combined = invoke("emit-c", canonical + """    STAY HERE _, _ = ioTcpListen(0)
    STAY HERE _, _, _ = ioWithStream("x", NEGATIVE, READ)

DO IT LEARN IT WELL READ(H: int) int
    TALK TO THE HAND H
    TAKE IT BACK H
""")
    subprocess.run(["cc", "-std=c17", "-fsyntax-only", "-x", "c", "-"],
                   text=True, input=combined, check=True)
    c = root / "probe.c"
    c.write_text("#define main program\n" + invoke("emit-c", canonical) + r"""
#undef main
#include <assert.h>
#include <sys/resource.h>
static int mode, calls;
static int count(void) {
    int n = 0;
    for (int i=0; i<256; i++) n += fcntl(i,F_GETFD) != -1;
    return n;
}
static int64_t inspect(String *path) {
    calls++;
    struct stat st;
    const char *p = path->bytes;
    assert(!strncmp(p,"work/",5) && !lstat(p,&st));
    assert((st.st_mode & 0777) == (mode%2 ? 0700 : 0600));
    if (mode < 2) {
        if (mode) {
            int fd = open(p,O_RDONLY | O_DIRECTORY);
            assert(fd >= 0 && !mkdirat(fd,"child",0700));
            assert(!symlinkat("../../../outside",fd,"child/link"));
            assert(!close(fd));
        }
    } else {
        assert(!(mode%2 ? rmdir(p) : unlink(p)));
        assert(!symlink("../outside",p));
    }
    return mode ? -9 : 0;
}
int main(void) {
    umask(0);
    int before = count();
    String parent = {.bytes="work",.length=4};
    TempBody callback = {.plain=inspect};
    // Exhaust only this process's descriptors between setup and callback.
    struct rlimit saved;
    assert(!getrlimit(RLIMIT_NOFILE,&saved));
    struct rlimit limited = {0,saved.rlim_max};
    assert(!setrlimit(RLIMIT_NOFILE,&limited));
    IoScope rollback = ioWithTempDir(&parent,callback);
    assert(!setrlimit(RLIMIT_NOFILE,&saved));
    assert(rollback.r2.present && equalIoError(rollback.r2.value,ioOpenError.value));
    assert(!calls && count()==before);
    for (int i=0; i<32; ++i) {
        for (mode=0; mode<4; ++mode) {
            IoScope r = mode%2 ? ioWithTempDir(&parent,callback) : ioWithTempFile(&parent,callback);
            assert(!r.r2.present && r.r0 == (mode ? -9 : 0));
            assert(r.r1.present == (mode>=2));
            if (mode>=2) assert(equalIoError(r.r1.value,ioWriteError.value));
            assert(!arc_live && count()==before);
        }
        String missing = {.bytes="absent",.length=6}, bad = {.bytes="w\0rk",.length=4};
        assert(ioWithTempFile(&missing,callback).r2.present);
        assert(ioWithTempDir(&bad,callback).r2.present);
        assert(ioWithTempFile(&ioEmpty,callback).r2.present);
        assert(count()==before && !arc_live);
    }
    assert(calls==128);
}
""")
    (root / "outside").mkdir()
    target = root / "outside/keep"
    target.write_text("safe")
    exe = root / "probe"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-o", exe], check=True)
    workers = [subprocess.Popen([exe], cwd=root) for _ in range(4)]
    for worker in workers:
        assert worker.wait(timeout=30) == 0
    entries = list((root / "work").iterdir())
    assert len(entries) == 256 and all(p.is_symlink() for p in entries)
    for replacement in entries:
        replacement.unlink()
    assert not any((root / "work").iterdir())
    assert target.read_text() == "safe"

example = Path("examples/temporary/main.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/temporary.txt").read_bytes()
