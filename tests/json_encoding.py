"""Token boundaries and independent JSON round trips in instrumented native code."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, path, *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def literal(tokens):
    return json.dumps(tokens, ensure_ascii=False).replace("{", r"\{").replace(
        "}", r"\}").replace(r"\u0000", r"\0")


invalid = [
    [], [""], ["s"], ['"x"'], ["true "], [" null"], ["tru", "e"], ["null", "false"],
    ["0\0"], ["+1"], ["NaN"], ["Infinity"], ["01"], ["-01"], ["-"], [".5"],
    ["1."], ["1e-"], ["1e"], ["1", ".0"], ["1", "2"], ["1e", "2"], ["1 2"],
    ["[]"], ["[", "1,2", "]"], ["[", "1", ",", "]"], ["[", "1", "2", "]"],
    ["[", "}"], ["[", "{"], ["{", "null", ":", "1", "}"], ["{", "s:x", "1", "}"],
    ["{", "s:x", ":", "1", ",", "}"], ["{", "s:x", ":", "1", ",", "s:x", ":", "2", "}"],
    ["{", "s:x\0y", ":", "0", ",", "s:x\0y", ":", "0", "}"],
    ["["]*65 + ["]"]*65,
]
source = r'''LEARN IT WELL PACK(TOKENS: [string]) string?
    TAKE IT BACK string.jsonEncode(TOKENS)

DO IT LEARN IT WELL MARK(S: string) [string]
    TALK TO THE HAND "once"
    TAKE IT BACK ["\{", "s:x\0y", ":", string.concat("s:", S), ",", "s:x\0z", ":", "[", "-0.10E+02", ",", "false", ",", "null", ",", "\{", "s:x\0y", ":", "true", "\}", "]", "\}"]

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        HASTA LA VISTA, BABY 2
    STAY HERE TEXT = string.decode(DATA)
    WHAT IF THIS IS A DREAM TEXT != NO CHANCE
        STAY HERE ENCODED = PACK(MARK(TEXT))
        WHAT IF THIS IS A DREAM ENCODED != NO CHANCE
            TALK TO THE HAND ENCODED
            STAY HERE AGAIN = PACK(string.jsonParse(ENCODED))
            WHAT IF THIS IS A DREAM AGAIN != NO CHANCE
                TALK TO THE HAND AGAIN == ENCODED
    STAY HERE ERROR = string.jsonError("[01]")
    WHAT IF THIS IS A DREAM ERROR != NO CHANCE
        TALK TO THE HAND ERROR
'''
source += f'''    STAY HERE DEEP = PACK({literal(["["]*64 + ["0"] + ["]"]*64)})
    WHAT IF THIS IS A DREAM DEEP != NO CHANCE
        TALK TO THE HAND DEEP
'''
for tokens in invalid:
    source += f"    TALK TO THE HAND PACK({literal(tokens)}) == NO CHANCE\n"

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    path.write_text(source)
    path.write_bytes(invoke("fmt", "--stdout"))
    invoke("fmt", "--check")
    assert invoke("fmt", "--stdout") == path.read_bytes()
    code = invoke("emit-c")
    assert code == invoke("emit-c", "--jobs", "2")
    marker = b"static const char *jsonRead(JsonReader *r) {"
    assert code.count(marker) == 1
    code = code.replace(marker, marker + b' fputs("read\\n",stderr);')
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    payload = "".join(map(chr, range(32))) + '"\\/雪😀é'
    (path.parent / "input").write_bytes(payload.encode())
    result = subprocess.run([exe], cwd=tmp, capture_output=True, timeout=10, check=True)
    assert b" live=0 live_bytes=0 " in result.stderr, result
    once, encoded, again, error, deep, *rejections = result.stdout.decode().split("\n")
    assert (once, again, error) == ("once", "AFFIRMATIVE", "byte 2: leading zero"), result
    assert json.loads(encoded) == {"x\0y": payload, "x\0z": [-10, False, None, {"x\0y": True}]}
    assert all(f"\\u{i:04x}" in encoded for i in range(32)) and "-0.10E+02" in encoded
    assert deep == "["*64 + "0" + "]"*64
    assert rejections == ["AFFIRMATIVE"]*len(invalid) + [""], result
    path.write_text("IT'S SHOWTIME\n    STAY HERE _ = string.jsonEncode([1])\n")
    invoke("emit-c", error=b"E010")
    # Exactly the explicit jsonParse and jsonError. No reads for any encode.
    reads = result.stderr.splitlines().count(b"read")
    assert reads == 2, reads
