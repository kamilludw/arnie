"""Native stdout ordering, write boundaries, errors and normal exit."""
import json
import os
import select
from pathlib import Path
import subprocess
import sys
import tempfile


def compile_source(*args, error=None):
    p = subprocess.run([sys.argv[1], args[0], source, *args[1:]], capture_output=True, timeout=30)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def build(body):
    source.write_text("IT'S SHOWTIME\n" + "".join("    " + s + "\n" for s in body))
    compile_source("build", "-o", exe)


def check(expected, status=0, broken=False):
    if broken:
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb") as pipe:
            p = subprocess.run([exe], stdout=pipe, stderr=subprocess.PIPE, timeout=10)
    else:
        p = subprocess.run([exe], capture_output=True, timeout=10)
        assert p.stdout == expected, p
    assert p.returncode == status and not p.stderr, p


def write(call, data):
    return f'STAY HERE _ = {call}(bytes.encode("{data}"))'


fragment = write("ioStdoutFragment", "a")
flush = "STAY HERE _ = ioStdoutFlush()"
with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "main.arn"
    exe = source.with_suffix("")
    source.write_text(r"""DO IT LEARN IT WELL MAKE() bytes
    TALK TO THE HAND 1
    TAKE IT BACK bytes.encode(string.concat("a", "\0b"))

IT'S SHOWTIME
    STAY HERE A = ioStdoutFragment(MAKE())
    TALK TO THE HAND A == NO CHANCE
    STAY HERE _ = ioStdoutFragment(bytes.encode("雪"))
    STAY HERE _ = ioStdout(bytes.encode("!"))
    STAY HERE _ = ioStdoutFragment(bytes.encode("z"))
    STAY HERE E = ioStdoutFlush()
    TALK TO THE HAND E == NO CHANCE
""")
    canonical = compile_source("fmt", "--stdout")
    source.write_bytes(canonical)
    compile_source("fmt", "--check")
    assert compile_source("fmt", "--stdout") == canonical
    code = compile_source("emit-c")
    assert compile_source("emit-c") == code
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == "1\na\0bAFFIRMATIVE\n雪!zAFFIRMATIVE\n".encode(), p
    assert b" live=0 live_bytes=0 " in p.stderr, p

    for call, diagnostic in [
        ('ioStdoutFragment("text")', "E010"),
        ("ioStdoutFragment()", "E021"),
        ("ioStdoutFlush(1)", "E021"),
        ("ioStdoutFragment(MISSING)", "E007"),
    ]:
        source.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + call + "\n")
        compile_source("check", error=diagnostic)
    for call in ['ioStdoutFragment(bytes.encode("x"))', "ioStdoutFlush()"]:
        source.write_text("IT'S SHOWTIME\n    " + call + "\n")
        compile_source("check", error="E020")
        source.write_text(f"""LEARN IT WELL BAD() IoError?
    TAKE IT BACK {call}

IT'S SHOWTIME
    TALK TO THE HAND 1
""")
        compile_source("check", error="E018")

    for end, status in [([], 0), (["ioStatus(7)"], 7), (["HASTA LA VISTA, BABY 0"], 0),
                        (["HASTA LA VISTA, BABY 9"], 9)]:
        build([fragment, *end])
        check(b"a", status)
        check(None, status or 1, broken=True)
    build([fragment, 'TALK TO THE HAND "b"', fragment, 'TALK TO THE HAND 2'])
    check(b"ab\na2\n")
    check(None, 1, broken=True)

    # Write failures reported to the caller can be handled explicitly.
    for prefix, call in [
        ([fragment], "ioStdoutFlush()"),
        ([fragment], 'ioStdout(bytes.encode("b"))'),
        ([], 'ioStdoutFragment(bytes.encode("' + "x" * 8192 + '"))'),
    ]:
        build([*prefix, "STAY HERE ERR = " + call,
               "WHAT IF THIS IS A DREAM ERR != NO CHANCE",
               "    WHAT IF THIS IS A DREAM ERR == IoError.Write",
               "        HASTA LA VISTA, BABY 0", "ioStatus(3)"])
        check(None, 0, broken=True)

    source.write_text("""COME OVER AND FIND OUT "last fragment"
    STAY HERE _ = ioStdoutFragment(bytes.encode("tail"))
""")
    report = json.loads(compile_source("test", "--json"))
    assert report["tests"][0]["output"] == "tail", report

    # Instrument actual stdio submissions, independent of libc's syscall buffering.
    probe = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
static size_t writes, flushes;
static size_t submit(const void *p, size_t n, size_t count, FILE *file) {
    if (file == stdout) ++writes;
    else if (file == stderr) fprintf(stderr,"%zu/%zu",writes,flushes);
    return fwrite(p,n,count,file);
}
static int drain(FILE *file) {
    if (file == stdout) ++flushes;
    return fflush(file);
}
#define fwrite submit
#define fflush drain
"""
    for n in [0, 1, 8191, 8192, 8193, 16385]:
        marker = write("ioStderr", "|")
        build([write("ioStdoutFragment", "x" * n), marker, flush, marker, flush,
               write("ioStdout", "y"), marker])
        code = compile_source("emit-c")
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe],
                       input=probe.encode() + code, check=True)
        p = subprocess.run([exe], capture_output=True, check=True)
        assert p.stdout == b"x" * n + b"y", p
        full, total = n // 8192, (n + 8191) // 8192
        assert p.stderr == f"{full}/{full}|{total}/{full+1}|{total+1}/{full+3}|".encode(), p

    # Simulate simultaneous producers as in parallel HTTP handlers. A call may
    # straddle a drain, but another producer must not overwrite its bytes.
    build([fragment, flush])
    parallel = b"#define main generatedMain\n" + compile_source("emit-c") + br"""
#undef main
#include <pthread.h>
static void *produce(void *arg) {
    String piece = {.bytes = arg, .length = 3};
    for (int i = 0; i < 10000; ++i)
        if (ioStdoutFragment(&piece).present) abort();
    return NULL;
}
int main(void) {
    pthread_t ids[4];
    char *labels[] = {"aaa","bbb","ccc","ddd"};
    for (int i = 0; i < 4; ++i)
        if (pthread_create(&ids[i],NULL,produce,labels[i])) abort();
    for (int i = 0; i < 4; ++i)
        if (pthread_join(ids[i],NULL)) abort();
    return ioStdoutFlush().present;
}
"""
    subprocess.run(["cc", "-std=c17", "-pthread", "-x", "c", "-", "-o", exe],
                   input=parallel, check=True)
    p = subprocess.run([exe], capture_output=True, check=True, timeout=10)
    assert len(p.stdout) == 120000 and not p.stderr, p
    pieces = [p.stdout[i:i+3] for i in range(0, len(p.stdout), 3)]
    for label in (b"aaa", b"bbb", b"ccc", b"ddd"):
        assert pieces.count(label) == 10000

    # A short submission may have written a prefix. Never retry it at exit.
    build([fragment, "STAY HERE E = ioStdoutFlush()",
           "WHAT IF THIS IS A DREAM E != NO CHANCE",
           "    WHAT IF THIS IS A DREAM E == IoError.Write",
           "        HASTA LA VISTA, BABY 7", "ioStatus(2)"])
    for fault in [b"#define fwrite(p,n,c,f) (fputc('!',f), (size_t)0)\n",
                  b"#define fflush(f) EOF\n"]:
        code = b"#define _POSIX_C_SOURCE 200809L\n#include <stdio.h>\n" + fault + compile_source("emit-c")
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe], input=code, check=True)
        check(b"!" if b"fwrite" in fault else b"a", 7)


    # Wait on stderr while the child blocks on stdin at each boundary.
    source.write_text(r"""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("/dev/stdin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _ = ioStdoutFragment(bytes.encode("first\n"))
        STAY HERE _ = ioStderr(bytes.encode("1"))
        STAY HERE _, _ = ioReadChunk(R, 1)
        STAY HERE _ = ioStdoutFlush()
        STAY HERE _ = ioStderr(bytes.encode("2"))
        STAY HERE _, _ = ioReadChunk(R, 1)
        STAY HERE _ = ioStdoutFragment(bytes.encode("next"))
        STAY HERE _ = ioStdout(bytes.encode("!"))
        STAY HERE _ = ioStderr(bytes.encode("3"))
        STAY HERE _, _ = ioReadChunk(R, 1)
        STAY HERE _ = ioClose(R)
""")
    compile_source("build", "-o", exe)
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as child:
        try:
            for marker, expected in [(b"1", b""), (b"2", b"first\n"), (b"3", b"next!")]:
                assert select.select([child.stderr], [], [], 10)[0]
                assert child.stderr.read(1) == marker
                if expected:
                    assert select.select([child.stdout], [], [], 10)[0]
                    assert child.stdout.read(len(expected)) == expected
                assert not select.select([child.stdout], [], [], 0)[0]
                child.stdin.write(b"x")
            assert child.communicate(timeout=10) == (b"", b"")
            assert child.returncode == 0
        finally:
            if child.poll() is None:
                child.kill()

    # Reuse an imported body across projects that differ only in whether the
    # entry point needs fragments. A cached print must use the correct path.
    helper = source.parent / "DISPLAY"
    helper.mkdir()
    (helper / "show.arn").write_text("""## Print a line.
TURN IT ON DO IT LEARN IT WELL SHOW() void
    TALK TO THE HAND "end"
    TAKE IT BACK
""")
    for buffered in (False, True, True, False):
        operation = "ioStdoutFragment" if buffered else "ioStdout"
        source.write_text(f"""I HAVE DETAILED FILES DISPLAY

IT'S SHOWTIME
    STAY HERE _ = {operation}(bytes.encode("first"))
    DISPLAY.SHOW()
""")
        compile_source("build", "-o", exe, "--cache", source.parent / "cache", "--jobs", "2")
        check(b"firstend\n")
