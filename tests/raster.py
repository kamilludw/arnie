"""Check immutable straight-alpha rasters and instrument generated C."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


source = r"""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL PACK(B: bytes) bytes?
    TAKE IT BACK bytes . raster ( B, 2, 2, 9 )

LEARN IT WELL WHOLE() bytes?
    STAY HERE LOCAL = bytes.raster(bytes.encode("abc\0"), 1, 1, 4)
    WHAT IF THIS IS A DREAM LOCAL != NO CHANCE
        TAKE IT BACK bytes.rasterCrop(LOCAL, 0, 0, 1, 1)
    TAKE IT BACK NO CHANCE

IT'S SHOWTIME
    STAY HERE RETAINED = WHOLE()
    WHAT IF THIS IS A DREAM RETAINED != NO CHANCE
        TALK TO THE HAND bytes.at(RETAINED, 6)
    STAY HERE B = bytes.concat(bytes.encode("abc\0defg!hijkLMN"), bytes.fromInt(255))
    STAY HERE A = B
    STAY HERE IM = PACK(B)
    WHAT IF THIS IS A DREAM IM != NO CHANCE
        STAY HERE W = bytes.rasterWidth(IM)
        STAY HERE H = bytes.rasterHeight(IM)
        WHAT IF THIS IS A DREAM W != NO CHANCE
            TALK TO THE HAND W
        WHAT IF THIS IS A DREAM H != NO CHANCE
            TALK TO THE HAND H
        STAY HERE TILE = bytes.rasterCrop(IM, MARK(1), MARK(0), MARK(1), MARK(2))
        WHAT IF THIS IS A DREAM TILE != NO CHANCE
            STAY HERE ROW = bytes.rasterRow(TILE, 1)
            WHAT IF THIS IS A DREAM ROW != NO CHANCE
                TALK TO THE HAND bytes.length(ROW)
                TALK TO THE HAND bytes.at(ROW, 0)
                TALK TO THE HAND bytes.at(ROW, 3)
        TALK TO THE HAND bytes.at(IM, 4)
        TALK TO THE HAND bytes.at(IM, 7)
        TALK TO THE HAND bytes.at(A, 8)
"""
expected = "99 2 2 1 0 1 2 4 76 255 97 0 33".split()
big = 9223372036854775807
bad = [f"rasterCrop(IM, {args})" for args in [
    "-1, 0, 1, 1", "0, -1, 1, 1", "0, 0, 0, 1", "1, 1, 1, 2",
    "1, 0, 2, 1", f"1, 1, {big}, 1", f"0, {big}, 1, 1"]]
bad += ["rasterRow(IM, -1)", "rasterRow(IM, 2)", "rasterWidth(A)", "rasterHeight(bytes.encode(\"\"))",
        "rasterRow(bytes.slice(IM, 0, 19), 0)", "rasterCrop(bytes.concat(IM, A), 0, 0, 1, 1)"]
bad += [f"raster(A, {args})" for args in ["0, 1, 4", "1, 0, 4", "2, 2, 7", "2, 2, 10",
                                         "-1, 1, 4", f"{big}, 1, 4", f"1, 3, {big}"]]
for call in bad:
    source += f"        TALK TO THE HAND bytes.{call} == NO CHANCE\n"
    expected.append("AFFIRMATIVE")

# Count copy calls and simultaneous allocation requests during each crop.
instrument = """
static size_t copied, allocated;
static void *measure_copy(void *d,const void *s,size_t n) {
    copied+=n;
    return memcpy(d,s,n);
}
static void *measure_alloc(size_t n) {
    allocated+=n;
    return malloc(n);
}
#undef memcpy
#define memcpy measure_copy
#define malloc measure_alloc
"""
probe = """
#undef main
#include <assert.h>
int main(void) {
    static char pixels[4096*4096*4];
    String raw = {.bytes=pixels,.length=sizeof pixels};
    assert(!raster(&raw,4097,1,16388,1,1,0,0).present);
    assert(!raster(&raw,1,4097,4,1,1,0,0).present);
    OptBytes frame = raster(&raw,4096,4096,16384,1,1,0,0);
    assert(frame.present && frame.value->length==sizeof pixels+4);
    assert(raster_width(frame.value).value==4096);
    for (int n=8; n<=4096; n*=512) {
        allocated=copied=0;
        OptBytes tile = raster_crop(frame.value,4096-n,4096-n,n,n,1,1,0,0);
        assert(tile.present && tile.value->length==(size_t)n*n*4+4);
        assert(copied==(n==8 ? 260 : 0));
        assert(allocated==(n==8 ? 9*sizeof(Part)+sizeof(String)+261 : 0));
        printf("%d %zu %zu%c",n,copied,allocated,10);
        arc(tile.value,0);
    }
    arc(frame.value,0);
    assert(!arc_live);
}
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    invoke(["check"], source)
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    flags = ["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
             "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe]
    subprocess.run(flags+["-DARNIE_ARC_STATS"], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for expr, error in [("bytes.raster(1, 1, 1, 4)", "E010"),
                        ("bytes.rasterCrop(bytes.encode(\"\"), 0, 0, 1, \"x\")", "E010"),
                        ("bytes.rasterRow(bytes.encode(\"\"))", "E021"),
                        ("bytes.length(bytes.rasterRow(bytes.encode(\"\"), 0))", "check against NO CHANCE")]:
        invoke(["check"], f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n", error)
    offset = c.index("typedef struct String String;")
    subprocess.run(flags, input="#define main program_main\n"+c[:offset]+instrument+c[offset:]+probe,
                   text=True, check=True)
    report = subprocess.check_output([exe], timeout=10, text=True)
    if "--measure" in sys.argv:
        print(report)
    example = Path("examples/binary/raster.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/raster.txt").read_text()
