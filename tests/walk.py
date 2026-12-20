"""Check walker control flow, generated C, effects and descriptor cleanup."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
visitor = """DO IT LEARN IT WELL VISIT(PATH: string, KIND: string) int
    TALK TO THE HAND PATH
    TALK TO THE HAND KIND
    WHAT IF THIS IS A DREAM PATH == "skip"
        TAKE IT BACK 1
    WHAT IF THIS IS A DREAM PATH == "stop"
        TAKE IT BACK 2
    TAKE IT BACK 0

"""


def invoke(command, source, code=None):
    path.write_text(source)
    p = subprocess.run([compiler, *command.split(), path], capture_output=True, text=True)
    if code:
        assert p.returncode == 1 and code in p.stderr, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / "main.arn"
    source = visitor + """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE N, E = ioWalk("tree", MARK(3), MARK(99), VISIT)
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
    I GUESS NOT
        ioStatus(1)
"""
    canonical = invoke("fmt --stdout", source)
    assert invoke("fmt --stdout", canonical) == canonical
    call = 'ioWalk("tree", 2, 3, VISIT)'
    for statement, code in [
        ('STAY HERE _, _ = ioWalk("tree", 2, 3, 0)', 'E010'),
        ('STAY HERE _, _ = ioWalk("tree", "2", 3, VISIT)', 'E010'),
        ('STAY HERE _, _ = ioWalk("tree", 2, 3)', 'E021'),
        ('STAY HERE _, _ = ioWalk("tree", 2, 3, )', 'E010'),
        ('STAY HERE _, _ = ioWalk("tree", , 3, VISIT)', 'E004'),
        (f'STAY HERE N, _ = {call}', 'E020'),
        (f'STAY HERE N, E = {call}\n    TALK TO THE HAND N', 'E010'),
    ]:
        invoke("check", visitor + "IT'S SHOWTIME\n    " + statement + "\n", code)
    invoke("check", visitor + f"""LEARN IT WELL PURE() int
    STAY HERE _, _ = {call}
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""", "E018")
    tree = root / "tree"
    tree.mkdir()
    for name in ("z", "stop", "skip", "a"):
        (tree / name).mkdir()
    (tree / "a/東京").touch()
    (tree / "skip/omitted").touch()
    (tree / "stop/omitted").touch()
    (tree / ".hidden").touch()
    (root / "alias").symlink_to("tree")
    (tree / "a/link").symlink_to("..")
    (tree / "z").chmod(0)
    try:
        path.write_text(canonical)
        p = subprocess.run([compiler, "run", path], cwd=root, capture_output=True, text=True, timeout=15)
        assert p.returncode == 0 and not p.stderr, p
        assert p.stdout.splitlines() == [
            "3", "99", ".hidden", "file", "a", "directory", "a/link", "link",
            "a/東京", "file", "skip", "directory", "stop", "directory", "6"], p
    finally:
        (tree / "z").chmod(0o700)

    # TCP includes fcntl.h early. Darwin must still expose O_NOFOLLOW.
    combined = invoke("emit-c", canonical + "    STAY HERE _, _ = ioTcpListen(0)\n")
    subprocess.run(["cc", "-std=c17", "-fsyntax-only", "-x", "c", "-"],
                   input=combined, text=True, check=True)
    c = root / "walk.c"
    c.write_text("#define main program\n" + invoke("emit-c", canonical) + r"""
#undef main
#include <assert.h>
static int action, calls, peak;
static int descriptors(void) {
    int n = 0;
    for (int i=0; i<256; ++i) n += fcntl(i,F_GETFD) != -1;
    return n;
}
static int64_t observe(String *path, String *kind) {
    if (++calls <= 128) {
        int n = descriptors();
        if (n > peak) peak = n;
    }
    if (action == 4) {
        assert(!strcmp(kind->bytes,"directory") && !strcmp(path->bytes,"swap"));
        assert(!rmdir("race/swap") && !symlink("../tree","race/swap"));
        return 0;
    }
    return action;
}
static void check(const char *root, int depth, int limit, int control, int expected, OptIoError error) {
    String name = {.bytes=root,.length=strlen(root)};
    int before = descriptors();
    calls = 0;
    action = control;
    peak = before;
    IoMetadata r = ioWalk(&name,depth,limit,(WalkVisitor){.plain=observe});
    assert(calls == expected && descriptors() == before && !arc_live);
    assert(r.r1.present == error.present);
    if (error.present) assert(equalIoError(r.r1.value,error.value));
    else assert(r.r0 == calls);
    if (expected >= 64) printf("%s visits=%d descriptors=%d\n",root,calls,peak-before);
}
int main(int argc, char **argv) {
    OptIoError ok = {0};
    if (argc == 2) {
        check(argv[1],128,5000,0,!strcmp(argv[1],"deep") ? 64 : 4096,ok);
        return 0;
    }
    check("tree",-1,9,0,0,ioArgumentError);
    check("tree",129,9,0,0,ioArgumentError);
    check("tree",1,-1,0,0,ioArgumentError);
    check("tree",0,9,0,0,ok);
    check("tree",3,0,0,0,ok);
    check("tree",1,99,0,5,ok);
    check("tree",3,3,0,3,ok);
    check("tree",3,99,2,1,ok);
    check("tree",3,99,3,1,ioArgumentError);
    check("alias/",3,99,0,0,ioOpenError);
    check("alias/a",3,99,0,0,ioOpenError);
    check("absent",1,1,0,0,ioOpenError);
    check("race",3,99,4,1,ioOpenError);
    check("blocked",3,99,1,1,ok);
    if (geteuid()) check("blocked",3,99,0,1,ioOpenError);
    return 0;
}
""")
    (root / "race/swap").mkdir(parents=True)
    blocked = root / "blocked/child"
    blocked.mkdir(parents=True)
    exe = root / "walk"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-o", exe], check=True)
    blocked.chmod(0)
    try:
        subprocess.run([exe], cwd=root, check=True, timeout=10)
    finally:
        blocked.chmod(0o700)
    if "--measure" in sys.argv:
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", exe], check=True)
        (root / "deep" / ("d/" * 64)).mkdir(parents=True)
        (root / "wide").mkdir()
        for i in range(4096):
            (root / "wide" / str(i)).touch()
        for name in ("deep", "wide"):
            subprocess.run(["/usr/bin/time", "-l", exe, name], cwd=root, check=True)

example = Path("examples/walk/main.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/walk.txt").read_bytes()
