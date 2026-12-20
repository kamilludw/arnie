"""Time alternating hits and misses on a parsed IPv6 prefix."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

probe = """
#undef main
#include <assert.h>
#include <time.h>

static String *packed(const char *s, int prefix) {
    Part part = {s,strlen(s)};
    String *text = build_string(&part,1,1,1,0,0);
    OptBytes b = ip_parse(text,prefix,1,1,0,0);
    arc(text,0);
    assert(b.present);
    return b.value;
}

int main(void) {
    String *net = packed("2001:db8::7/65",1);
    String *volatile addresses[] = {
        packed("2001:db8::1",0), packed("2001:db8::8000:0:0:1",0)
    };
    for (int round=0; round<10; round++) {
        int count = 0;
        clock_t start = clock();
        for (int i=0; i<2000000; i++) {
            OptBool r = ip_contains(net,addresses[i&1]);
            assert(r.present && r.value == !(i&1));
            count += r.value;
        }
        clock_t elapsed = clock()-start;
        assert(count == 1000000);
        if (round) printf("%.3f%c",1000.0*elapsed/CLOCKS_PER_SEC,10);
    }
    arc(net,0);
    arc(addresses[0],0);
    arc(addresses[1],0);
}
"""
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    source = Path(__file__).parents[1] / "examples/ip/network.arn"
    c = subprocess.check_output([sys.argv[1], "emit-c", source], text=True)
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", root / "probe"],
                   input="#define main program_main\n"+c+probe, text=True, check=True)
    lines = subprocess.check_output([root / "probe"], text=True).splitlines()
    print(lines, statistics.median(map(float, lines)), "ms")
