"""Count actual scanner passes and spelling allocations in the uppercase seed."""
from pathlib import Path
import subprocess
import tempfile

probe = r'''
#define main checker
#include "seed/scanner.c"
#undef main
static void observe(const char *phase, size_t bytes) {
    (void)bytes;
    if (phase) printf("%s %zu\n",phase,arc_allocations);
}
int main(int argc, char **argv) {
    checker_observe = observe;
    return checker(argc,argv) || arc_live;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp, "probe")
    src = Path(tmp, "project.arn")
    subprocess.run(["cc", "-std=c17", "-I.", "-x", "c", "-", "-o", exe],
                   input=probe.encode(), check=True)
    start = "IT'S SHOWTIME\r\n    STAY HERE ITEM_2 = 42\r\n"
    for expression, count in [('ITEM_2', 1), ('"literal"', 1), ('"item {ITEM_2}"', 2)]:
        use = "    STAY HERE _ = ITEM_2\r\n" if expression == '"literal"' else ""
        src.write_bytes((start + use + f"    TALK TO THE HAND {expression}\r\n").encode())
        events = subprocess.check_output([exe, "check-arnie", ".", src], text=True).splitlines()
        visits = [int(row.split()[1]) for row in events if row.startswith("SYNTAX.TARGET_NAMES ")]
        parsed = int(next(row for row in events if row.startswith("SYNTAX.PARSE_PROJECT ")).split()[1])
        assert (len(visits), parsed - visits[0]) == (count, 0), (expression, events)
    data = (start + '    TALK TO THE HAND "outer {"inner {badName}"}"\r\n').encode()
    src.write_bytes(data)
    result = subprocess.run(["build/arnie", "check", src, "--json"], capture_output=True)
    assert result.returncode == 1 and not result.stdout, result
    import json
    message = json.loads(result.stderr)
    assert message["code"] == "E004" and data[message["start"]:message["end"]] == b"badName", message
