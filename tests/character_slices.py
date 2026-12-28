"""Check scalar offsets, ownership, evaluation order and checked call spans."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True, timeout=30)
    if error:
        assert p.returncode == 1 and not p.stdout and error.encode() in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def execute(program, expected):
    source.write_text(program)
    formatted = invoke("fmt", "--stdout")
    source.write_bytes(formatted)
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == formatted
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-Werror=unused-variable", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, timeout=30, check=True)
    assert p.stdout == expected.encode(), p
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p
    return code, p.stderr


program = r'''DO IT LEARN IT WELL SOURCE() string
    TALK TO THE HAND "source"
    TAKE IT BACK string.concat("猫e", "́😀\0Z")

DO IT LEARN IT WELL MARK(I: int) int
    TALK TO THE HAND I
    TAKE IT BACK I

LEARN IT WELL PART(S: string, A: int, B: int) string
    TAKE IT BACK string.slice(S,A,B)

IT'S SHOWTIME
    TALK TO THE HAND string.slice(SOURCE(), MARK(1), MARK(4))
    LIQUID METAL S = string.concat("猫e", "́😀\0Z")
    STAY HERE ALL = PART(S, 0, string.length(S))
    S = PART(S, 2, 5)
    TALK TO THE HAND S
    TALK TO THE HAND PART("", 0, 0)
'''
text = "猫é😀\0Z"
expected = "source\n1\n4\n" + text[1:4] + "\n" + text[2:5] + "\n\n"
for lo in range(len(text)+1):
    for hi in range(lo, len(text)+1):
        program += f"    TALK TO THE HAND PART(ALL, {lo}, {hi})\n"
        expected += text[lo:hi] + "\n"

long_input = r'''IT'S SHOWTIME
    LIQUID METAL S = "猫é😀\0"
    LIQUID METAL N = 1
    REPEAT N < 65536
        S = string.concat(S, S)
        N *= 2
    TALK TO THE HAND string.slice(S, 1, 2)
    TALK TO THE HAND string.slice(S, 2, 4)
    TALK TO THE HAND string.slice(S, 327678, 327680)
    TALK TO THE HAND string.slice(S, 327680, 327680)
    TALK TO THE HAND string.slice(S, 0, 327680) == S
'''

with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / "main.arn"
    source.write_text("""IT'S SHOWTIME
    TALK TO THE HAND string . slice ("é", 1, 2)
""")
    assert invoke("run") == "́\n".encode()
    if Path(sys.argv[1]).name == "arnie":
        for command in ("ir", "ir-opt", "emit-ir"):
            invoke(command, error="unsupported IR body")
    execute(program, expected)
    code, stats = execute(long_input, "e\ń😀\n😀\0\n\nAFFIRMATIVE\n")
    # Sixteen doublings and only the two multibyte partial results allocate.
    assert stats.startswith(b"ARC allocations=18 "), stats
    assert b"text_split(" not in code and b"code_points(" not in code
    for lo, hi in [(-1, 0), (1, -1), (1, 0), (0, 2), (2, 2),
                   (-2**63, 1), (0, 2**63-1)]:
        expr = f'string.slice("😀", {lo}, {hi})'
        source.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n")
        invoke("check")
        assert invoke("run", error="range out of bounds") == b"line 2: character range out of bounds\n"
    for args, error in [('1, 0, 0', 'E010'), ('"x", "0", 1', 'E010'),
                        ('"x", 0, NEGATIVE', 'E010'), ('"x", 0', 'E021'),
                        ('"x", 0, 1, 2', 'E021'), ('S, 0, 1', 'E007')]:
        source.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND string.slice({args})\n")
        assert invoke("check", error=error) == invoke("emit-c", error=error)
    source.write_text("""IT'S SHOWTIME
    TALK TO THE HAND string.slice("x", 0, 1
""")
    invoke("check", error="E021")
    source.write_text(program.replace("string.slice(S,A,B)", "string.slice(S, MARK(A), B)"))
    invoke("check", error="E018")
    for call, kind in [('string.slice("😀", 1, 2)', "character"),
                       ('bytes.slice(bytes.encode("x"), 1, 2)', "byte")]:
        data = f'COME OVER AND FIND OUT "bounds"\n    NO FEAR {call} == {call}\n'.encode()
        source.write_bytes(data)
        p = subprocess.run([sys.argv[1], "test", source, "--json"], capture_output=True, timeout=30)
        assert p.returncode == 1 and not p.stderr, p
        case, = json.loads(p.stdout)["tests"]
        start = data.index(call.encode())
        assert case["message"] == f"{kind} range out of bounds", case
        assert (case["line"], case["column"], case["start"], case["end"]) == (
            2, 13, start, start + len(call.encode())), case
