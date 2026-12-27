"""Check runtime decimal conversion on a native driver."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

valid = [
    "0", "-0", "-.0e+4", "+.5", "1.", "0004", "-000.25E+01", "1.e2",
    "5e-324", "2e-324", "-1e-99999", "2.2250738585072014e-308",
    "1.7976931348623157e308", "1.7976931348623158e308", "0e99999999999",
    "9007199254740993", "9007199254740995",
    "1.00000000000000011102230246251565404236316680908203125",
    "1.000000000000000111022302462515654042363166809082031251",
    "1" + "0" * 500 + "e-500",
]
invalid = [
    "", "+", "-", ".", "+.", "e1", ".e2", "1e", "1E+", "1e-", "1e1e2",
    "++1", "1..", "1.2x", " 1", "1 ", "1\n", "\t1", "1\0", "1\0" "2.3",
    "1,25", "1_0", "１２", "0x1p2", "inf", "-Infinity", "NaN",
    "1.7976931348623159e308", "-1e309", "1e99999999999",
]
source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK "{S}.25"

IT'S SHOWTIME
    STAY HERE X = float . parse (MARK("7"))
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
"""
expected = ["7", "7.25"]
for i, s in enumerate(valid + invalid):
    literal = json.dumps(s, ensure_ascii=False).replace("\\u0000", "\\0")
    source += f"    STAY HERE N{i} = float.parse({literal})\n"
    if s in valid:
        source += f"    WHAT IF THIS IS A DREAM N{i} != NO CHANCE\n        TALK TO THE HAND N{i}\n"
        expected.append(format(float(s), ".17g"))
    else:
        source += f"    TALK TO THE HAND N{i} == NO CHANCE\n"
        expected.append("AFFIRMATIVE")

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"

    def driver(command, *args, error=None):
        p = subprocess.run([sys.argv[1], command, path, *args], capture_output=True, text=True)
        if error:
            assert p.returncode == 1 and error in p.stderr, p
        else:
            assert p.returncode == 0 and not p.stderr, p
        return p.stdout

    path.write_text(source)
    path.write_text(driver("fmt", "--stdout"))
    driver("fmt", "--check")
    assert driver("run").splitlines() == expected
    c = driver("emit-c")
    # Require an active comma radix on macOS, even when launched in the C locale.
    probe = r"""
#include <locale.h>
#include <assert.h>
static void probe(void) {
    if (!setlocale(LC_NUMERIC,"fr_FR.UTF-8")) {
#ifdef __APPLE__
        abort();
#else
        return;
#endif
    }
    assert(*localeconv()->decimal_point == ',');
    String dot = {.bytes="1.25",.length=4}, comma = {.bytes="1,25",.length=4};
    OptFloat x = parse_float(&dot);
    assert(x.present && x.value == 1.25 && !parse_float(&comma).present);
    assert(strtod("1,25",NULL) == 1.25);
    assert(setlocale(LC_NUMERIC,"C"));
}
"""
    entry = "int main(void){"
    assert entry in c
    path.with_suffix(".c").write_text(c.replace(entry, probe + entry + "\nprobe();"))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", path.with_suffix(".c"),
                    "-o", exe, "-lm"], check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == expected and " live=0 live_bytes=0 " in p.stderr, p

    for expr, error in [('float.parse(1)', "E010"), ('float.parse()', "E021"),
                        ('float.parse("1", "2")', "E021"), ('float.parse("1") + 1.0', "E010")]:
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n")
        driver("check", error=error)
