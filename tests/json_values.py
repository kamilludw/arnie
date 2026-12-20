"""Native JSON fixtures independent of compiler-generated text."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile


def compile_unit(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, path, *args], text=True, capture_output=True)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


source = r'''LEARN IT WELL PARSE(S: string) [string]
    TAKE IT BACK string . jsonParse ( S )

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND "once"
    TAKE IT BACK string.concat("", S)

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE PARTS = PARSE(MARK(S))
            STAY HERE OUT = string.jsonEncode(PARTS)
            STAY HERE BAD = string.jsonError(S)
            WHAT IF THIS IS A DREAM OUT != NO CHANCE
                TALK TO THE HAND OUT
                TALK TO THE HAND BAD == NO CHANCE
            I GUESS NOT
                TALK TO THE HAND list.length(PARTS)
                WHAT IF THIS IS A DREAM BAD != NO CHANCE
                    TALK TO THE HAND BAD
    STAY HERE MADE = string.jsonEncode(["[", "s:a\n", ",", "false", "]"])
    WHAT IF THIS IS A DREAM MADE != NO CHANCE
        TALK TO THE HAND MADE
'''
for i, tokens in enumerate([[], ['1', '2'], ['true '], ['[1]'], ['[', ']','null'],
                            ['[', '1', ',', ']'], ['"x"'], ['0x1'], [''],
                            ['{', 's:a', ':', '1', ',', 's:a', ':', '2', '}']]):
    args = json.dumps(tokens).replace('{', r'\{').replace('}', r'\}')
    source += f'    STAY HERE E{i} = string.jsonEncode({args})\n    TALK TO THE HAND E{i} == NO CHANCE\n'

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(source)
    path.write_text(compile_unit('fmt', '--stdout'))
    compile_unit('fmt', '--check')
    c = compile_unit('emit-c')
    assert c == compile_unit('emit-c', '--jobs', '2')
    exe = path.with_suffix('')
    subprocess.run(['cc', '-std=c17', '-DARNIE_ARC_STATS', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', '-x', 'c', '-', '-o', exe],
                   input=c, text=True, check=True)
    valid = [
        (' \t\r\nnull ', 'null'), ('-0.00E-999', '-0.00E-999'),
        ('['*64+'0'+']'*64, '['*64+'0'+']'*64),
        (r'{"z": [true, false, null, {}, []], "a":"\u0000\b\f\n\r\t\"\\\/"}',
         r'{"z":[true,false,null,{},[]],"a":"\u0000\u0008\u000c\u000a\u000d\u0009\"\\/"}'),
        (r'"\u007f\u0080\u07ff\u0800\uffff\ud800\udc00\udbff\udfff"',
         '"\x7f\u0080\u07ff\u0800\uffff\U00010000\U0010ffff"'),
        ('{"":0,"a":{"":1},"é":2,"é":3}', '{"":0,"a":{"":1},"é":2,"é":3}'),
    ]
    wide = json.dumps({str(k): k for k in range(1000)}, separators=(',', ':'))
    valid.append((wide, wide))
    invalid = [
        ('', 0, 'value'), ('1 2', 2, 'trailing'), ('01', 1, 'leading zero'),
        ('-01', 2, 'leading zero'), ('+', 0, 'value'), ('1.', 2, 'digit'),
        ('1e+', 3, 'digit'), ('NaN', 0, 'value'), ('fals', 4, 'literal'),
        ('[1,]', 3, 'value'), ('[1 2]', 3, 'comma'), ('{"x":1,}', 7, 'key'),
        ('{"x"0}', 4, 'colon'), ('{"a":1,"a":2}', 7, 'duplicate key'),
        (r'{"é":0,"\u00e9":1}', 8, 'duplicate key'),
        (r'{"\u0000":1,"\u0000":2}', 12, 'duplicate key'),
        (r'"é\q"', 4, 'escape'), (r'"\u00X0"', 5, 'hex digit'),
        (r'"\ud800"', 7, 'low surrogate'), (r'"\ud800\u0041"', 7, 'low surrogate'),
        (r'"\udc00"', 1, 'unpaired surrogate'), ('"a\0"', 2, 'control'),
        ('"a\n"', 2, 'control'), ('"a', 2, 'closing quote'), ('\ufeff0', 0, 'value'),
        ('['*65+']'*65, 64, 'depth'), ('{"a":'*65+'0'+'}'*65, 320, 'depth'),
    ]
    for text, expected in [(s, v+'\nAFFIRMATIVE') for s, v in valid] + [
            (s, f'0\nbyte {offset}: {why}') for s, offset, why in invalid]:
        (path.parent / 'input').write_bytes(text.encode())
        p = subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=10)
        assert p.returncode == 0 and 'live=0 live_bytes=0 ' in p.stderr, p
        assert p.stdout == f'once\n{expected}\n["a\\u000a",false]\n' + 'AFFIRMATIVE\n'*10, (text, p)
    for op, code in [('jsonParse(1)', 'E010'), ('jsonError()', 'E021'),
                     ('jsonEncode("x")', 'E010'), ('jsonParse("", "")', 'E021')]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = string.{op}\n")
        compile_unit('emit-c', error=code)
