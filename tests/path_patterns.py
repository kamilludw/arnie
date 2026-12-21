"""Exercise guarded glob calls and fault-inject readdir in generated C."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

compiler = Path(sys.argv[1]).resolve()


def invoke(command, source, code=None):
    path.write_text(source)
    result = subprocess.run([compiler, *command.split(), path], capture_output=True, text=True)
    if code:
        assert result.returncode == 1 and code in result.stderr, result
    else:
        assert not result.returncode and not result.stderr, result
    return result.stdout


source = """LEARN IT WELL MATCHED() bool
    STAY HERE OK, ERR = ioMatch("?", "東")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TAKE IT BACK OK
    TAKE IT BACK NEGATIVE

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL SHOW(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

IT'S SHOWTIME
    TALK TO THE HAND MATCHED()
    STAY HERE HIT, ISSUE = ioMatch(SHOW("a*"), SHOW("abc"))
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        TALK TO THE HAND HIT
    STAY HERE PATHS, ERR = ioGlob("tree", "*/*.arn", MARK(2), MARK(99))
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        REPEAT NAME in PATHS
            TALK TO THE HAND NAME
    I GUESS NOT
        ioStatus(1)
"""

probe = r"""
#undef main
#include <assert.h>
static String str(const char *s) {
    return (String){.bytes=s,.length=strlen(s)};
}
static void match(const char *pattern, const char *path, int expected) {
    String p = str(pattern), s = str(path);
    IoMatch result = ioMatch(&p,&s);
    if (expected < 0)
        assert(result.r1.present && equalIoError(result.r1.value,ioArgumentError.value));
    else assert(!result.r1.present && result.r0 == expected);
}
static void check(const char *root, const char *pattern, int depth, int limit,
                  int count, OptIoError error) {
    String r = str(root), p = str(pattern);
    IoNames names = ioGlob(&r,&p,depth,limit);
    assert(names.r1.present == error.present && names.r0.length == count);
    if (error.present) assert(equalIoError(names.r1.value,error.value));
    String **items = count ? (String **)names.r0.store->items : NULL;
    for (int i=1; i<count; ++i) assert(strcmp(items[i-1]->bytes,items[i]->bytes)<0);
    arcList(names.r0,0);
    assert(!arc_live);
}
int main(int argc, char **argv) {
    OptIoError ok = {0};
    char stars[1026], input[1025];
    memset(input,'a',1024);
    input[1024] = 0;
    for (int i=0; i<1024; i+=2) memcpy(stars+i,"*a",2);
    strcpy(stars+1024,"b");
    if (argc > 1) {
        if (!strcmp(argv[1],"wide")) check("wide","*.arn",1,8192,8192,ok);
        else for (int i=0; i<32; ++i) match(stars,input,0);
        return 0;
    }
    match(stars,input,0);
    char boundary[4098];
    memset(boundary,'*',4097);
    boundary[4097] = 0;
    match(boundary,"",-1);
    boundary[4096] = 0;
    match(boundary,"",1);
    match("","",1);
    match("*","",1);
    match("**","a/b",0);
    match("a/?","a/東",1);
    match("a?b","a/b",0);
    match("[^x]","/",0);
    match("[/]","/",0);
    match("a//b","a/b",0);
    match("[a-zA-Z][0-9]","X5",1);
    match("[^a-z]","a",0);
    match("[東-森]","東",1);
    match("\\*\\?\\[\\\\","*?[\\",1);
    match("[\\-\\]]","]",1);
    match("x[","y",-1);
    match("[]","",-1);
    match("[a-]","z",-1);
    match("[z-a]","",-1);
    match("x\\","",-1);
    check("tree","*",128,99,3,ok);
    check("tree","*/*.arn",1,99,0,ok);
    check("tree","*/*.arn",2,3,1,ok);
    check("tree","*",0,1,0,ok);
    check("tree","*",1,0,0,ok);
    check("tree","*",129,1,0,ioArgumentError);
    check("tree","*",1,-1,0,ioArgumentError);
    check("alias/a","*",2,99,0,ioOpenError);
    check("missing","*",0,0,0,ioOpenError);
    check("missing","[",1,1,0,ioArgumentError);
    check("","*",1,1,0,ioPathError);
    fail_read = 2;
    check("tree","*",2,99,0,ioReadError);
    return 0;
}
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    path = root / "main.arn"
    canonical = invoke("fmt --stdout", source)
    assert invoke("fmt --stdout", canonical) == canonical
    for call, code in [
        ('ioMatch(1, "x")', 'E010'),
        ('ioMatch("x")', 'E021'),
        ('ioGlob(".", "*", 1, "2")', 'E010'),
        ('ioGlob(".", , 1, 2)', 'E004'),
    ]:
        invoke("check", "IT'S SHOWTIME\n    STAY HERE _, _ = " + call + "\n", code)
    for call in ['ioMatch("*", "x")', 'ioGlob(".", "*", 1, 2)']:
        invoke("check", f"IT'S SHOWTIME\n    STAY HERE X, E = {call}\n    TALK TO THE HAND X\n", "E010")
    invoke("check", source.replace('ioMatch("?", "東")', 'ioGlob(".", "*", 1, 2)'), "E018")

    tree = root / "tree"
    (tree / "a").mkdir(parents=True)
    (tree / ".hidden").touch()
    (tree / "alias").symlink_to("a")
    (root / "alias").symlink_to("tree")
    for name in ["z.arn", ".a.arn"]:
        (tree / "a" / name).touch()
    generated = invoke("emit-c", canonical)
    result = subprocess.run([compiler, "run", path], cwd=root, text=True, capture_output=True)
    assert result.returncode == 0 and not result.stderr, result
    assert result.stdout.splitlines() == ["AFFIRMATIVE", "a*", "abc", "AFFIRMATIVE", "2", "99", "a/.a.arn", "a/z.arn"], result
    c = root / "probe.c"
    c.write_text("#define main program\n" + generated.replace("static IoNames directoryNames", """
static int fail_read;
static struct dirent *read_entry(DIR *dir) {
    if (fail_read && !--fail_read) { errno = EIO; return NULL; }
    return readdir(dir);
}
#define readdir read_entry
static IoNames directoryNames""") + probe)
    exe = root / "probe"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-o", exe], check=True)
    subprocess.run([exe], cwd=root, timeout=15, check=True)
    if "--measure" in sys.argv:
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", exe], check=True)
        (root / "wide").mkdir()
        for i in range(8192):
            (root / "wide" / f"{i}.arn").touch()
        for mode in ["wide", "stars"]:
            samples = []
            for _ in range(10):
                start = time.perf_counter()
                subprocess.run([exe, mode], cwd=root, timeout=15, check=True)
                samples.append(1000 * (time.perf_counter() - start))
            print(mode, statistics.median(samples[1:]), "ms")
