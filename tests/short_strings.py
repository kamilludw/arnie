"""Check short values across tasks, byte updates and instrumented native calls."""
from pathlib import Path
import subprocess
import sys
import tempfile


program = r'''
LEARN IT WELL PARTS(S: string) [string]
    TAKE IT BACK string.split(S, "")

LEARN IT WELL CHECK(XS: [string]) bool
    TAKE IT BACK PARTS(string.join(XS, "")) == XS

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE XS = PARTS(string.concat("A\0", "é🦋"))
    HE HAD TO SPLIT
        STAY HERE A = CHECK(XS)
        STAY HERE B = CHECK(XS)
    TALK TO THE HAND A && XS == ["A", "\0", "é", "🦋"]
    TALK TO THE HAND B
    TALK TO THE HAND string.join(XS, "")
    LIQUID METAL DATA = bytes.slice(bytes.encode("xA"), MARK(1), MARK(2))
    STAY HERE SNAP = DATA
    STAY HERE NEXT = bytes.writeBE(DATA, 0, 1, 255)
    WHAT IF THIS IS A DREAM NEXT != NO CHANCE
        DATA = NEXT
    TALK TO THE HAND bytes.at(DATA, 0)
    TALK TO THE HAND bytes.at(SNAP, 0)
    DATA = bytes.fromInt(65)
    DATA = bytes.concat(DATA, bytes.fromInt(0))
    TALK TO THE HAND DATA == bytes.encode("A\0")
    TALK TO THE HAND bytes.at(bytes.fromInt(65), 0)
    TALK TO THE HAND string.decode(bytes.fromInt(255)) == NO CHANCE
    TALK TO THE HAND string.jsonParse("[0,1]") == ["[", "0", ",", "1", "]"]
    TALK TO THE HAND string.replace("xx", "x", "")
    TALK TO THE HAND string.replace("xy", "y", "")
    TALK TO THE HAND string.join([], "")
    TALK TO THE HAND string.join(["", ""], "\0")
    TALK TO THE HAND string.trim(" A ")
'''
expected = "AFFIRMATIVE\nAFFIRMATIVE\nA\0é🦋\n1\n2\n255\n65\nAFFIRMATIVE\n65\nAFFIRMATIVE\nAFFIRMATIVE\n\nx\n\n\0\nA\n".encode()

# Run ARC instrumentation separately from concurrent tasks. Count result
# allocations, excluding list storage, scratch space and caller inputs.
probe = r"""
#undef main
#include <assert.h>
static size_t previous;
static size_t allocated(void) {
    size_t count = arc_allocations - previous;
    previous = arc_allocations;
    return count;
}
static void measure(List items, size_t n) {
    assert(items.length == (int64_t)n);
    printf("%zu %zu\n",allocated(),arc_bytes);
    arcList(items,0);
    assert(!arc_live && !arc_bytes);
}
int main(void) {
    String empty = {.bytes=""}, a = {.bytes="A",.length=1};
    String json = {.bytes="[0,1]",.length=5};
    char data[4096];
    String input = {.bytes=data,.length=sizeof data};
    for (size_t i=0; i<sizeof data; ++i) data[i] = (char)(i%128);
    measure(text_split(&input,&empty,1,1,0,0),4096);
    for (size_t i=0; i<sizeof data; i+=4) memcpy(data+i,"🦋",4);
    measure(text_split(&input,&empty,1,1,0,0),1024);
    measure(jsonParse(&json,1,1,0,0),5);
    for (int i=0; i<4096; ++i) {
        data[0] = (char)i;
        String *x = octet(i%256,1,1,1,0,0);
        String *y = slice(&input,0,1,1,1,1,0,0);
        assert(same(x,y) && x->length == 1 && (unsigned char)x->bytes[0] == i%256);
        assert(!x->bytes[1] && !y->bytes[1]);
        arc(x,0);
        arc(y,0);
    }
    printf("%zu\n",allocated());
    String *e = &empty;
    List one = list_append((List){0},&e,sizeof e,TEXT_STRING);
    List two = list_append(one,&e,sizeof e,TEXT_STRING);
    String *single = text_join(two,&a,1,1,0,0);
    String *replaced = text_replace(&json,&json,&a,1,1,0,0);
    assert(same(single,&a) && same(replaced,&a));
    arc(single,0);
    arc(replaced,0);
    arcList(two,0);
    arcList(one,0);
    String *results[] = {text_join((List){0},&a,1,1,0,0),
                         slice(&input,1,1,1,1,1,0,0),
                         text_replace(&a,&a,&empty,1,1,0,0),
                         text_replace(&a,&a,&json,1,1,0,0)};
    for (int i=0; i<4; ++i) {
        assert(same(results[i],i == 3 ? &json : &empty));
        arc(results[i],0);
    }
    printf("%zu\n",allocated());
    assert(arc_allocations + arc_retains == arc_releases);
    return arc_report();
}
"""


def run(*args):
    p = subprocess.run(args, capture_output=True)
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    src = Path(directory) / "main.arn"
    unit, exe = src.with_suffix(".c"), src.with_suffix("")
    compiler = sys.argv[1]
    src.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
    assert b"byte_strings" not in run(compiler, "emit-c", src)
    src.write_text(program.lstrip())
    run(compiler, "fmt", src, "--check")
    assert run(compiler, "fmt", src, "--stdout") == src.read_bytes()
    code = run(compiler, "emit-c", src)
    assert code == run(compiler, "emit-c", src)
    unit.write_bytes(code)
    flags = ["cc", "-std=c17", "-pthread", "-fno-sanitize-recover=all", unit, "-o", exe]
    for sanitizer in ["thread", "address,undefined"]:
        run(*flags, "-fsanitize=" + sanitizer)
        assert run(exe) == expected
    for expr, diagnostic in [
        ('string.split(1, "")', "E010"),
        ('bytes.fromInt(256)', "byte range out of bounds"),
        ('bytes.slice(bytes.encode("x"), -1, 0)', "byte range out of bounds"),
        ('bytes.slice(bytes.encode("x"), 2, 2)', "byte range out of bounds"),
    ]:
        src.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n")
        p = subprocess.run([compiler, "run", src], capture_output=True)
        assert p.returncode == 1 and not p.stdout and diagnostic.encode() in p.stderr, p
    unit.write_bytes(code + probe.encode())
    run(*flags, "-fsanitize=address,undefined", "-Dmain=app", "-DARNIE_ARC_STATS")
    p = subprocess.run([exe], capture_output=True)
    assert p.returncode == 0 and b" live=0 live_bytes=0 " in p.stderr, p
    assert p.stdout == b"0 0\n1024 78848\n0 0\n0\n1\n", p
