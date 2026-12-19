"""Compare single buffers and streamed chunks with Python RFC 4648 codecs."""
import base64
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(N: int, S: string) string
    TALK TO THE HAND N
    TAKE IT BACK S

LEARN IT WELL HEX(B: bytes) string?
    TAKE IT BACK bytes.baseEncode(B, "hex")

IT'S SHOWTIME
    STAY HERE X = bytes . baseDecode (MARK(1, "aB"), MARK(2, "hex"))
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND bytes.at(X, 0)
    TALK TO THE HAND HEX(bytes.encode("")) != NO CHANCE
"""
    expected = ["1", "2", "171", "AFFIRMATIVE"]
    for option, codec in [("hex", bytes.hex), ("base64", base64.b64encode),
                          ("base64url", base64.urlsafe_b64encode),
                          ("base64raw", base64.b64encode),
                          ("base64urlraw", base64.urlsafe_b64encode)]:
        for n in range(8):
            data = b"foobar"[:n] if n < 7 else bytes([251, 255, 0, 251])
            encoded = codec(data)
            if isinstance(encoded, bytes):
                encoded = encoded.decode()
            if option.endswith("raw"):
                encoded = encoded.rstrip("=")
            key = option.upper() + str(n)
            raw = [f"bytes.fromInt({b})" for b in data]
            chunks = ", ".join(raw)
            text = ", ".join(f'"{c}"' for c in encoded)
            buf = 'bytes.encode("")'
            for item in raw:
                buf = f"bytes.concat({buf}, {item})"
            source += f'    STAY HERE B{key} = {buf}\n'
            for suffix, binary, string in [("", "B"+key, f'"{encoded}"'),
                                           ("Chunks", f"[{chunks}]", f"[{text}]")]:
                name = key + suffix.upper()
                source += f"""    STAY HERE E{name} = bytes.baseEncode{suffix}({binary}, "{option}")
    WHAT IF THIS IS A DREAM E{name} != NO CHANCE
        TALK TO THE HAND E{name}
    STAY HERE D{name} = bytes.baseDecode{suffix}({string}, "{option}")
    WHAT IF THIS IS A DREAM D{name} != NO CHANCE
        TALK TO THE HAND D{name} == B{key}
"""
                expected.extend([encoded, "AFFIRMATIVE"])
    for option, cases in [
        ("hex", ["0", "gg", "01 ", "é"]),
        ("base64", ["A", "Zg", "Zg=", "Zg===", "Zm9=", "Zh==", "=AAA",
                    "Z=g=", "Zg==AA==", "Zg==\u0020", "-_8="]),
        ("base64url", ["+/8="]), ("base64raw", ["Zg==", "Zh", "A"]),
        ("base64urlraw", ["+/8", "-_9"]), ("bogus", [""])]:
        for value in cases:
            source += f'    TALK TO THE HAND bytes.baseDecodeChunks(["{value[:1]}", "", "{value[1:]}"], "{option}") == NO CHANCE\n'
            expected.append("AFFIRMATIVE")
    source += '    TALK TO THE HAND bytes.baseEncode(bytes.encode(""), "") == NO CHANCE\n'
    expected.append("AFFIRMATIVE")
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == list(map(str, expected)), p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for call, code in [('baseEncode("", "hex")', "E010"), ('baseDecode("", 0)', "E010"),
                       ('baseEncodeChunks([""], "hex")', "E010"),
                       ('baseDecodeChunks([bytes.encode("")], "hex")', "E010"),
                       ('baseEncode(bytes.encode(""))', "E021"),
                       ('baseDecode("", "hex", 1)', "E021")]:
        invoke(["check"], f"""IT'S SHOWTIME
    TALK TO THE HAND bytes.{call} == NO CHANCE
""", code)
    for expr, col, kind in [('bytes.baseEncodeChunks([1], "hex") == NO CHANCE', 45, "bytes"),
                            ('bytes.baseDecodeChunks([1], "hex") == NO CHANCE', 45, "string"),
                            ('string.join([2], ",")', 34, "string")]:
        invoke(["check"], f"IT'S SHOWTIME\n    TALK TO THE HAND {expr}\n",
               f"{path}:2:{col}: E010: expected [{kind}]\n"
               f"expected [{kind}], received [int]\n"
               "help: Use a value of the expected type.\n")
