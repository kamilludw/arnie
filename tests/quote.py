"""Check literal decoding, format stability and generated code."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "


def reject(source, message):
    path.write_bytes(source)
    bad = subprocess.run([compiler, "check", path], capture_output=True)
    assert bad.returncode == 1 and message in bad.stderr, bad


def check(source, expected, mode="emit-c"):
    path.write_text(source)
    formatted = subprocess.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, mode, path])
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", executable],
                   input=c, check=True)
    run = subprocess.run([executable], capture_output=True, check=True)
    assert run.stdout == expected and not run.stderr, run
    return c


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "quote.arn"
    executable = path.with_suffix("")
    zero = entry + r'"a\012{42}\0z\\0"' + "\n"
    expected = b"a\x001242\x00z\\0\n"
    check(zero, expected)
    if "--ir" in sys.argv:
        check(zero, expected, "emit-ir")
    reject((entry + '"a\x00z"\n').encode(), b"E001")
    reject((entry + '"a\\1z"\n').encode(), b"E006")
    reject(b'COME OVER AND FIND OUT "test\\0name"\n    TALK TO THE HAND 1\n', b"E006")

    def literal(value):
        escapes = dict(zip('\0\n\r\t"\\{}', '0nrt"\\{}'))
        return '"' + ''.join('\\' + escapes[c] if c in escapes else c for c in value) + '"'

    program = """LEARN IT WELL ROUND_TRIP(S: string) string?
    TAKE IT BACK string.unquote(string.quote(S))

DO IT LEARN IT WELL TRACE(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

DO IT LEARN IT WELL SHOW(S: string) void
    TALK TO THE HAND string.quote(S)
    STAY HERE T = ROUND_TRIP(S)
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND T
    TAKE IT BACK

IT'S SHOWTIME
    TALK TO THE HAND string.concat(string.quote(TRACE("a")), string.quote(TRACE("b")))
"""
    want = ['a', 'b', '"a""b"']
    alphabet = ['\0', '7', '"', '\\', '{', '}', '\n', '\r', '\t', '猫', '🙂', 'ёж']
    values = ['', 'a\0123', '{TRACE(42)}', ''.join(alphabet)]
    values += [a+b for a in alphabet for b in alphabet]
    for value in values:
        program += f'    SHOW({literal(value)})\n'
        want.extend([literal(value), value])
    for invalid in ['', '"', 'a', '"" ', ' ""', '"a" + "b"', '"\\', '"\\"', '"\\x00"',
                    '"\\1"', '"\\u0000"', '"\n"', '"\r"', '"a\0b"', '"""', '"x" # comment']:
        program += f'    TALK TO THE HAND string.unquote({literal(invalid)}) == NO CHANCE\n'
        want.append("AFFIRMATIVE")
    program += r'''    STAY HERE DATA = string.unquote(TRACE("\"\{TRACE(42)\}\""))
    WHAT IF THIS IS A DREAM DATA != NO CHANCE
        TALK TO THE HAND DATA
'''
    want.extend(['"{TRACE(42)}"', '{TRACE(42)}'])
    c = check(program, ('\n'.join(want)+'\n').encode())
    # Feed the actual runtime spellings back through the source parser.
    spelling = subprocess.check_output([executable]).split(b'\n', 3)[3]
    replay = "IT'S SHOWTIME\n"
    for value in values:
        line, spelling = spelling.split(b'\n', 1)
        replay += '    TALK TO THE HAND ' + line.decode() + '\n'
        spelling = spelling[len(value.encode())+1:]
    check(replay, ('\n'.join(values)+'\n').encode())
    for expression, message in [
        ('string.quote(1)', b'E010: expected string'),
        ('string.unquote(1)', b'E010: expected string'),
        ('string.quote()', b'E021: missing built-in argument'),
        ('string.unquote("a", "b")', b'E021: expected'),
        ('string.quote(string.unquote("x"))', b'E010: check against NO CHANCE'),
    ]:
        reject((entry + expression + '\n').encode(), message)

    if "--measure" in sys.argv:
        prelude = b"""
#include <stdlib.h>
#include <assert.h>
static size_t allocated;
static void *count_malloc(size_t n) {
    allocated += n;
    return malloc(n);
}
#define malloc count_malloc
#define main program_main
"""
        probe = br"""
#undef main
int main(void) {
    char data[4096];
    String s = {.bytes=data, .length=sizeof data};
    for (int i=0; i<2; ++i) {
        memset(data,i ? 0 : 'a',sizeof data);
        allocated = 0;
        String *q = quote_string(&s,1,1,0,0);
        size_t cost = allocated;
        allocated = 0;
        OptString u = unquote_string(q,1,1,0,0);
        assert(u.present && same(&s,u.value));
        printf("%zu/%zu %zu/%zu\n",cost,s.length,allocated,q->length);
        arc(u.value,0);
        arc(q,0);
        assert(!arc_live);
    }
}
"""
        subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", executable],
                       input=prelude+c+probe, check=True)
        subprocess.run([executable], check=True)
