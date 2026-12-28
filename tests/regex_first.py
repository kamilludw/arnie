"""Compare first-match captures and scalar work with a one-result scan."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

cases = [
    ("", "", [0, 0]),
    ("é", "()", [0]*4),
    ("🦋猫", "$", [2, 2]),
    ("🦋猫", "(a?)猫", [1, 2, 1, 1]),
    ("b", "(a)b", []),
    ("b", "(a)?b", [-1]),
    ("", "(", [-1]),
    ("", "()"*9, [-3]),
    ("", "("*129, [-2]),
    ("é"*128, "é"*128, [0, 128]),
    ("a", "()"*8 + "a", [0, 1] + [0]*16),
    ("abaaa", "(a+)", [0, 1, 0, 1]),
    ("🦋aaa!", "((a+)(a*))", [1, 4, 1, 4, 1, 4, 4, 4]),
    ("aaab", "(a*)(a+)b$", [0, 4, 0, 2, 2, 3]),
    ("axbxbc", "(a.*)b", [0, 5, 0, 4]),
    ("a" + "猫"*4096, "^(a)", [0, 1, 0, 1]),
]


def check(path, call):
    program = f"""LEARN IT WELL FIRST(S: string, P: string) [int]
    TAKE IT BACK {call}

IT'S SHOWTIME
"""
    expected = []
    for i, (s, p, offsets) in enumerate(cases):
        args = ", ".join(json.dumps(x, ensure_ascii=False) for x in (s, p))
        program += f"""    STAY HERE M{i} = FIRST({args})
    TALK TO THE HAND list.length(M{i})
    REPEAT I in M{i}
        TALK TO THE HAND I
"""
        expected.extend(map(str, [len(offsets), *offsets]))
    path.write_text(program)
    driver = sys.argv[1]
    formatted = subprocess.check_output([driver, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    assert subprocess.check_output([driver, "fmt", path, "--stdout"]) == formatted
    code = subprocess.check_output([driver, "emit-c", path])
    decoder = b"static uint32_t next_scalar(const unsigned char *bytes, size_t *i) {"
    assert code.count(decoder) == 1
    code = code.replace(decoder, b"static size_t decoded;\n" + decoder + b" ++decoded;")
    code += b"""
#undef main
int main(void) {
    int status = program();
    printf("%zu\\n",decoded);
    return status;
}
"""
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-Dmain=program", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10, check=True)
    lines = p.stdout.splitlines()
    assert lines[:-1] == expected and "live=0 live_bytes=0 " in p.stderr, p
    return int(lines[-1])


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    first = check(path, "string.regex(S, P)")
    bounded = check(path, "string.regexAll(S, P, 1)")
    assert 0 < first <= bounded < 1024, (first, bounded)
