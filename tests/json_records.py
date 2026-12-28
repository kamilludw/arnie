"""Exercise typed JSON, including syntax precedence and partial record cleanup."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

from small_allocations import meter


def literal(text):
    return json.dumps(text, ensure_ascii=False).replace("{", r"\{").replace("}", r"\}")


def wide(count, strings=False):
    fields = {f"FIELD{i}": f'line {i}\n雪\0' if strings else 10000+i for i in range(128)}
    kind = "string" if strings else "int"
    schema = "".join(f"    {name}: {kind}\n" for name in fields)
    data = literal(json.dumps(dict(reversed(fields.items())), separators=(",", ":")))
    expected = literal(json.dumps(fields, ensure_ascii=False, separators=(",", ":")).replace(
        r"\n", r"\u000a"))
    return f"""WHAT'S IN THIS ROW
{schema}
IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT I < {count}
        STAY HERE R = string.jsonDecode({data}, ROW)
        WHAT IF THIS IS A DREAM R == NO CHANCE
            HASTA LA VISTA, BABY 1
        STAY HERE OUT = string.jsonWrite(R)
        WHAT IF THIS IS A DREAM OUT == NO CHANCE
            HASTA LA VISTA, BABY 2
        WHAT IF THIS IS A DREAM OUT != {expected}
            HASTA LA VISTA, BABY 2
        I += 1
    TALK TO THE HAND I
""", f"{count}\n".encode()


def generate(compiler, path, program):
    path.write_text(program)
    fmt = sp.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(fmt)
    sp.run([compiler, "fmt", path, "--check"], check=True)
    code = sp.check_output([compiler, "emit-c", path])
    assert code == sp.check_output([compiler, "emit-c", path, "--jobs", "2"])
    return code


def probe(compiler, path, strings):
    source, expected = wide(1, strings)
    code = generate(compiler, path, source).decode()
    # Measure up to the first write, so verification of all fields is outside the sample.
    marker = "static OptString jsonWrite(int type, const void *in, CODEC_SITE) {"
    assert code.count(marker) == 1
    code = code.replace(marker, marker + ' printf("%zu %zu\\n",requests,peak);')
    unit = meter + "#define main program\n" + code + """
#undef main
int main(void) { int rc=program(); assert(!live); return rc; }
"""
    exe = path.with_suffix("")
    sp.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
            "-x", "c", "-", "-o", exe], input=unit, text=True, check=True)
    p = sp.run([exe], capture_output=True, check=True)
    row, output = p.stdout.split(b"\n", 1)
    assert output == expected and not p.stderr, p
    return tuple(map(int, row.split()))


def semantics(compiler, path):
    source = r"""WHAT'S IN THIS ROW
    NAME: string
    NOTE: string?
    NEXT: STATE

WHAT THE HELL ARE YOU STATE
    DONE(string, int, float, bool)

LEARN IT WELL READ(S: string) ROW?
    TAKE IT BACK string.jsonDecode(S, ROW)

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND "once"
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
"""
    valid = r' { "NEXT" : [ "D\u004fNE" , "\u0000", -9223372036854775808, 1.5e1, false ], "NOTE": null, "N\u0041ME": "\uD83D\uDE00\n" } '
    source += f"""    STAY HERE R = READ(MARK({literal(valid)}))
    WHAT IF THIS IS A DREAM R != NO CHANCE
        STAY HERE OUT = string.jsonWrite(R)
        WHAT IF THIS IS A DREAM OUT != NO CHANCE
            TALK TO THE HAND OUT
    TALK TO THE HAND string.jsonIssue({literal(valid)}, ROW) == NO CHANCE
"""
    expected = ["once", r'{"NAME":"😀\u000a","NOTE":null,"NEXT":["DONE","\u0000",-9223372036854775808,15,false]}',
                "AFFIRMATIVE"]
    for i, (text, issue) in enumerate([
        ('{"NAME":"owned","NEXT":["DONE","partial",0,1,null]}', '$.NEXT[4]: expected bool'),
        ('{"NOTE":"owned","NAME":"x"}', '$.NEXT: missing'),
        ('{"NAME":"owned","X":1}', '$: unknown field'),
        ('{"NAME":1,"NOTE":"x"}', '$.NAME: expected string'),
        (r'{"NAME":1,"N\u0041ME":"duplicate"}', 'byte 10: duplicate key'),
        (r'{"NAME":1,"NOTE":"\q"}', 'byte 19: escape'),
        ('{"NEXT":["DONE","x",1.0,0,true]}', '$.NEXT[2]: expected int'),
        ('{"NEXT":["DONE","x",0,1e999,true]}', '$.NEXT[3]: expected float'),
        ('{"NEXT":["DONE","x",0]}', '$.NEXT[3]: expected float'),
        ('{"NEXT":[]}', '$.NEXT[0]: unknown variant'),
        ('['*64 + ']'*64, '$: expected object'),
        ('['*65 + ']'*65, 'byte 64: depth'),
    ]):
        source += f"""    STAY HERE ERR{i} = string.jsonIssue({literal(text)}, ROW)
    WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
        TALK TO THE HAND ERR{i}
    TALK TO THE HAND READ({literal(text)}) == NO CHANCE
"""
        expected.extend([issue, "AFFIRMATIVE"])
    schema = ''.join(f"WHAT'S IN THIS ROW{i}\n    X: ROW{i+1}\n\n" for i in range(63))
    text = '{"X":'*64 + '"ok"' + '}'*64
    schema += """WHAT'S IN THIS ROW63
    X: string

"""
    entry = f"""    STAY HERE DEEP = string.jsonDecode({literal(text)}, ROW0)
    WHAT IF THIS IS A DREAM DEEP != NO CHANCE
        STAY HERE S = string.jsonWrite(DEEP)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            TALK TO THE HAND S == {literal(text)}
"""
    expected.append("AFFIRMATIVE")
    code = generate(compiler, path, schema + source + entry)
    marker = b"static String *jsonToken(JsonReader *r, const char *data, size_t size) {"
    assert code.count(marker) == 1
    code = code.replace(marker, marker + b' fputc(84,stderr);')
    exe = path.with_suffix("")
    sp.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe], input=code, check=True)
    p = sp.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == expected and " live=0 live_bytes=0 " in p.stderr, p
    return p.stderr.index("ARC allocations=")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "main.arn"
        compiler = sys.argv[1]
        calls = semantics(compiler, path)
        assert calls == 0, calls
        rows = [probe(compiler, path, strings) for strings in (False, True)]
        print("128 fields (requests, peak bytes)", rows)
        # Leave headroom below the original 543/1055 requests and 21626/22820 bytes.
        for requests, peak in rows:
            assert requests < 500 and peak < 21000, rows
