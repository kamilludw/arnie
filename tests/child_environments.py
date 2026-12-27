"""Use a synthetic environment for every child and probe only named fixture keys."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
fixture = {"PATH": "/usr/bin:/bin", "SAMPLE": "old", "Sample": "mixed", "EMPTY": ""}
fixture.update({f"EXTRA{i}": "tail" for i in range(300)})


def invoke(command, *args, error=None):
    p = subprocess.run([compiler, command, source, *args], cwd=root, env=fixture,
                       text=True, capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "main.arn"
    for name, tail in [("ioRunInherit", ""), ("ioRunTimedInherit", ", 5000")]:
        call = f'{name}(["/usr/bin/printenv", "SAMPLE"], [], 16{tail})'
        statement = f'STAY HERE N, _, _, E = {call}'
        body = "IT'S SHOWTIME\n    " + statement + "\n"
        main = body + "    WHAT IF THIS IS A DREAM E == NO CHANCE\n        TALK TO THE HAND N\n"
        source.write_text(main)
        invoke("check")
        assert ("#define ARNIE_TIMED_CAPTURE" in invoke("emit-c")) == bool(tail)
        if compiler.name == "arnie":
            for operation in ("ir", "ir-opt", "emit-ir"):
                invoke(operation, error="unsupported IR body")
        for text, error in [
            (main.replace("[]", "[1]"), "E010"),
            (main.replace("16", '"16"'), "E010"),
            (main.replace(", 16", ""), "E021"),
            (main.replace("_, _, E", "_, E"), "E021"),
            (main.replace("_, _, E", "_, _, _"), "E020"),
            (body + "    TALK TO THE HAND N\n", "E010"),
            (main.replace("N,", "bad,"), "E004"),
            (main.replace("Inherit", "Inheritt"), "E019"),
            (main.replace("[], 16", "[] 16"), "E005"),
            (f"LEARN IT WELL PURE() int\n    STAY HERE _, _, _, _ = {call}\n    TAKE IT BACK 0\n\n"
             "IT'S SHOWTIME\n    TALK TO THE HAND PURE()\n", "E018"),
        ]:
            source.write_text(text)
            invoke("emit-c", error=error)

    # Plain and quoted mentions leave the seventh variant unavailable.
    six = "LEARN IT WELL CODE(E: IoError) int\n    HOW DO I LOOK E\n" + "".join(
        f"        {variant}\n            TAKE IT BACK 0\n"
        for variant in ("Argument", "Encoding", "Path", "Open", "Read", "Write"))
    plain = """
IT'S SHOWTIME
    TALK TO THE HAND "ioRunTimedInherit("
    STAY HERE _, _, _, _ = ioRunInherit(["/bin/echo"], [], 0)
"""
    source.write_text(six + plain)
    invoke("check")
    timed = plain.replace("ioRunInherit(", "ioRunTimedInherit(").replace("[], 0)", "[], 0, 1)")
    source.write_text(six + timed)
    invoke("check", error="E024: missing match arm")
    source.write_text(six + """
LEARN IT WELL ioRunTimedInherit() int
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE RESULT = ioRunTimedInherit()
    TALK TO THE HAND RESULT
""")
    subprocess.run([compiler, "check", source], env=dict(fixture, ARNIE_NAMES="compat"), check=True)

    # Forwarding a complete result list also selects timed capture. No other
    # timed operation in the program can supply the missing runtime helpers.
    for name, overrides, data in [
        ("ioRunTimed", '["SAMPLE=old"]', ""),
        ("ioRunTimedInput", '["SAMPLE=old"]', 'bytes.encode(""), '),
        ("ioRunTimedInherit", "[]", ""),
    ]:
        call = f'{name}(["/usr/bin/printenv", "SAMPLE"], {overrides}, {data}32, 5000)'
        for expr in (call, f"({call})"):
            forward = f"""DO IT LEARN IT WELL RUN() (int, bytes, bool, IoError?)
    TAKE IT BACK {expr}

IT'S SHOWTIME
    STAY HERE N, B, CUT, ERR = RUN()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND N == 0 && !CUT && B == bytes.encode("old\\n")
"""
            source.write_text(forward)
            assert invoke("run") == "AFFIRMATIVE\n"
            source.write_text(six + "\n" + forward)
            invoke("check", error="E024: missing match arm")

    # Check that an override removes the old entry even for children that
    # enumerate a name more than once. Preserve opaque inherited value bytes.
    child = r"""
#include <string.h>
int main(int argc, char **argv, char **env) {
    int found = 0, raw = 0;
    for (; *env; ++env) {
        if (!strncmp(*env,"SAMPLE=",7)) {
            ++found;
            if (strcmp(*env,"SAMPLE=new")) return 2;
        }
        if (!strcmp(*env,"RAW=\xff")) ++raw;
    }
    return found!=1 || raw!=1;
}
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", "inspect"],
                   input=child, cwd=root, env=fixture, text=True, check=True)
    program = """DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK string.concat(A, "")

DO IT LEARN IT WELL NUMBER(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE N, B, CUT, E = ioRunTimedInherit([MARK("/usr/bin/printenv"), "SAMPLE"], [MARK("SAMPLE=new=value")], NUMBER(3), NUMBER(2147483647))
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND CUT
        TALK TO THE HAND ioStdout(B) == NO CHANCE
"""
    expected = ["/usr/bin/printenv", "SAMPLE=new=value", "3", "2147483647",
                "0", "AFFIRMATIVE", "newAFFIRMATIVE"]
    program += """    STAY HERE CODE, _, _, ERROR = ioRunInherit(["./inspect"], ["SAMPLE=new"], 0)
    WHAT IF THIS IS A DREAM ERROR == NO CHANCE
        TALK TO THE HAND CODE
"""
    expected.append("0")
    entries = ", ".join(f'"K{i}=v"' for i in range(256))
    for i, (name, key, overrides, value) in enumerate([
        ("ioRunInherit", "SAMPLE", "", "old"),
        ("ioRunInherit", "SAMPLE", '"SAMPLE=new=value"', "new=value"),
        ("ioRunTimedInherit", "SAMPLE", '"SAMPLE="', ""),
        ("ioRunInherit", "Sample", '"SAMPLE=new"', "mixed"),
        ("ioRunInherit", "EMPTY", "", ""),
        ("ioRunTimedInherit", "EXTRA299", entries, "tail"),
        ("ioRunInherit", "K255", entries, "v"),
        ("ioRun", "SAMPLE", "", None),
        ("ioRunTimed", "SAMPLE", '"OTHER=x"', None),
    ]):
        tail = ", 5000" if "Timed" in name else ""
        program += f"""    STAY HERE N{i}, B{i}, _, E{i} = {name}(["/usr/bin/printenv", "{key}"], [{overrides}], 65536{tail})
    WHAT IF THIS IS A DREAM E{i} == NO CHANCE
        TALK TO THE HAND N{i}
        TALK TO THE HAND ioStdout(B{i}) == NO CHANCE
"""
        expected.extend(["1"] if value is None else ["0", value])
        expected.append("AFFIRMATIVE")
    failures = [
        ('ioRunInherit([], [], 1)', "Argument"),
        ('ioRunInherit(["/bin/echo"], ["X"], 1)', "Argument"),
        ('ioRunInherit(["/bin/echo"], ["=x"], 1)', "Argument"),
        ('ioRunInherit(["/bin/echo"], ["SAMPLE=", "SAMPLE=x"], 1)', "Argument"),
        (f'ioRunInherit(["/bin/echo"], [{entries}, "K256="], 1)', "Argument"),
        ('ioRunTimedInherit(["/bin/echo"], ["bad"], 1, 0)', "Argument"),
        ('ioRunTimedInherit([""], [], 0, 0)', "Path"),
        ('ioRunTimedInherit(["./missing"], [], 65537, 0)', "Argument"),
        ('ioRunTimedInherit(["./missing"], [], 0, -1)', "Argument"),
        ('ioRunTimedInherit(["./missing"], [], 0, 2147483648)', "Argument"),
        ('ioRunTimedInherit(["./missing"], [], 0, 0)', "Timeout"),
        ('ioRunTimedInherit(["/bin/sleep", "2"], [], 0, 20)', "Timeout"),
        ('ioRunInherit(["printenv"], ["PATH=/usr/bin"], 1)', "Open"),
    ]
    for i, (call, kind) in enumerate(failures):
        program += f"""    STAY HERE _, _, _, ERR{i} = {call}
    WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
        TALK TO THE HAND ERR{i} == IoError.{kind}
"""
        expected.append("AFFIRMATIVE")
    program += """    STAY HERE ZERO = string.decode(bytes.fromInt(0))
    WHAT IF THIS IS A DREAM ZERO != NO CHANCE
        STAY HERE _, _, _, INVALID = ioRunInherit(["/bin/echo"], [string.concat("KEY=", ZERO)], 1)
        WHAT IF THIS IS A DREAM INVALID != NO CHANCE
            TALK TO THE HAND INVALID == IoError.Argument
"""
    expected.append("AFFIRMATIVE")
    source.write_text(program.replace("N, B, CUT", "N,B,CUT"))
    assert invoke("fmt", "--stdout") == program
    source.write_text(program)
    invoke("fmt", "--check")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", "probe"],
                   cwd=root, env=fixture, input=invoke("emit-c"), text=True, check=True)
    p = subprocess.run(["./probe"], cwd=root, env=dict(fixture, RAW=b"\xff"), timeout=10, text=True,
                       capture_output=True, check=True)
    assert " live=0 live_bytes=0 " in p.stderr and p.stderr.count("\n") == 1, p
    assert p.stdout.splitlines() == expected, p.stdout

    # Inject a slow environment read to check that setup uses the same deadline.
    source.write_text("""IT'S SHOWTIME
    STAY HERE _, _, _, E = ioRunTimedInherit(["/usr/bin/touch", "spawned"], [], 0, 20)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        TALK TO THE HAND E == IoError.Timeout
""")
    slow = """#include <crt_externs.h>
#include <time.h>
static char ***slow_environment(void) {
    nanosleep(&(struct timespec){0,100000000},NULL);
    return _NSGetEnviron();
}
#define _NSGetEnviron slow_environment
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", "slow"], cwd=root, env=fixture,
                   input=slow + invoke("emit-c"), text=True, check=True)
    assert subprocess.check_output(["./slow"], cwd=root, env=fixture, timeout=5) == b"AFFIRMATIVE\n"
    assert not (root / "spawned").exists()
