"""Time verified round trips in generated C, grouped by encoded byte count."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

probe = """
#undef main
#include <assert.h>
#include <time.h>

static double sample(int width) {
    int64_t high = width == 10 ? INT64_MAX : (INT64_C(1) << (7*width-1))-1;
    clock_t start = clock();
    for (int i=0; i<500000; i++) {
        int64_t n = (i & 1) ? high : -1-high;
        String *wire = write_varint(n,1,1,0,0);
        Varint result = read_varint(wire,0);
        assert(wire->length == (size_t)width && result.r1 == width);
        assert(result.r0.present && result.r0.value == n);
        arc(wire,0);
    }
    return 0.5 * CLOCKS_PER_SEC / (clock()-start);
}

int main(void) {
    for (int round=0; round<10; round++) {
        double rates[10];
        for (int i=0; i<10; i++) {
            int k = (round+i)%10;
            rates[k] = sample(k+1);
        }
        if (round) for (int i=0; i<10; i++)
            printf("%.3f%c",rates[i],i == 9 ? 10 : 32);
    }
}
"""
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    source = Path(__file__).parents[1] / "examples/binary/varints.arn"
    c = subprocess.check_output([sys.argv[1], "emit-c", source], text=True)
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", root / "probe"],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    lines = subprocess.check_output([root / "probe"], text=True).splitlines()
    for width, rates in enumerate(zip(*(map(float, line.split()) for line in lines)), 1):
        print(width, rates, statistics.median(rates))
