"""Time validated native path operations outside the default verification suite."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    source = root / "main.arn"
    source.write_text("""IT'S SHOWTIME
    TALK TO THE HAND ioClean(".")
""")
    c = subprocess.check_output([sys.argv[1], "emit-c", source], text=True)
    probe = """
#undef main
#include <time.h>
#include <assert.h>
static double sample(size_t n) {
    char *data = malloc(4*n);
    assert(data);
    for (size_t i=0; i<n; ++i) memcpy(data+4*i,"x/y/",4);
    String s = {.bytes=data,.length=4*n};
    String root = {.bytes=".",.length=1};
    clock_t start = clock();
    for (int i=0; i<100; i++) {
        String *clean = ioClean(&s);
        IoResult rel = ioRel(&s,&root);
        assert(clean->length == 4*n-1 && !memcmp(clean->bytes,data,4*n-1));
        assert(!rel.r1.present && rel.r0->length == 6*n-1);
        for (size_t j=0; j<6*n-1; ++j) assert(rel.r0->bytes[j] == "../"[j%3]);
        arc(clean,0);
        arc(rel.r0,0);
    }
    double ms = 1000.0*(clock()-start)/CLOCKS_PER_SEC;
    free(data);
    return ms;
}
int main(void) {
    for (int i=0; i<10; i++) {
        double times[2];
        for (int j=0; j<2; j++) {
            int k = (i+j)%2;
            times[k] = sample(4096u << k);
        }
        if (i) printf("%.3f %.3f%c",times[0],times[1],10);
    }
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", root / "probe"],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    lines = subprocess.check_output([root / "probe"], text=True).splitlines()
    for size, times in zip([8192, 16384], zip(*(map(float, line.split()) for line in lines))):
        print(size, times, statistics.median(times))
